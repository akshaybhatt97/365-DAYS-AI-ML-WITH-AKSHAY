"""Tiny in-process trace collector for the local HTTP demo; not an OTel SDK.
Uses W3C version-00 traceparent syntax across actual HTTP requests.
Only explicitly selected operational metadata is recorded.
"""
import re, secrets, threading, time
from contextvars import ContextVar
from contextlib import contextmanager
from functools import wraps
from urllib.request import urlopen
from urllib.error import HTTPError

CURRENT=ContextVar('trace_context',default=None)
ACTIVE={}
LOCK=threading.Lock()
PATTERN=re.compile(r'^00-([0-9a-f]{32})-([0-9a-f]{16})-01$')

def uid(n): return secrets.token_hex(n)

class Collector:
    def __init__(self):
        self.trace_id=uid(16); self.zero=time.perf_counter_ns(); self.rows=[]; self.ids=set(); self.lock=threading.Condition()
    def now(self): return (time.perf_counter_ns()-self.zero)/1e6
    def register(self,id):
        with self.lock: self.ids.add(id)
    def add(self,row):
        with self.lock:
            self.rows.append(dict(row))
            self.lock.notify_all()
    def has(self,id):
        with self.lock: return id in self.ids
    def export(self):
        with self.lock:
            # HTTP clients can finish reading before server handlers finish recording.
            self.lock.wait_for(lambda: len(self.rows)==len(self.ids),timeout=1)
            return sorted(self.rows,key=lambda s:(s['start_ms'],s['span_id']))

@contextmanager
def trace_run():
    c=Collector()
    with LOCK: ACTIVE[c.trace_id]=c
    token=CURRENT.set((c,None))
    try: yield c
    finally:
        CURRENT.reset(token)
        with LOCK: ACTIVE.pop(c.trace_id,None)

@contextmanager
def span(name,service,kind='internal'):
    context=CURRENT.get()
    if not context:
        yield {}; return
    c,parent=context; ident=uid(8); c.register(ident)
    row={'trace_id':c.trace_id,'span_id':ident,'parent_span_id':parent,'name':name,'service':service,'kind':kind,'start_ms':c.now(),'status':'OK'}
    token=CURRENT.set((c,ident))
    try: yield row
    except BaseException as exc:
        row.update(status='ERROR',error_type=type(exc).__name__)
        raise
    finally:
        row['duration_ms']=round(max(0,c.now()-row['start_ms']),3)
        row['start_ms']=round(row['start_ms'],3)
        c.add(row); CURRENT.reset(token)

def trace_header():
    context=CURRENT.get()
    if not context or not context[1]: return None
    c,id=context
    return f'00-{c.trace_id}-{id}-01'

def incoming(value):
    if not isinstance(value,str): return None
    match=PATTERN.fullmatch(value)
    if not match: return None
    trace_id,parent=match.groups()
    with LOCK: c=ACTIVE.get(trace_id)
    return (c,parent) if c is not None and c.has(parent) else None

def server_span(service,operation):
    def decorate(fn):
        @wraps(fn)
        def wrapped(handler,*args,**kwargs):
            context=incoming(handler.headers.get('traceparent'))
            if not context: return fn(handler,*args,**kwargs)
            token=CURRENT.set(context)
            try:
                with span(operation,service,'server') as row:
                    handler._trace_row=row
                    try: return fn(handler,*args,**kwargs)
                    finally: handler._trace_row=None
            finally: CURRENT.reset(token)
        return wrapped
    return decorate

def record_response(handler,status):
    row=getattr(handler,'_trace_row',None)
    if row is not None:
        row['http_status']=status
        if status>=400: row['status']='ERROR'

@contextmanager
def client_request(request,service,operation,timeout):
    with span(operation,service,'client') as row:
        header=trace_header()
        if header: request.add_header('traceparent',header)
        try:
            with urlopen(request,timeout=timeout) as response:
                row['http_status']=response.status
                yield response
        except HTTPError as exc:
            row['http_status']=exc.code
            raise
