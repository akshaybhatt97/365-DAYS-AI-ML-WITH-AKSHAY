import argparse, json
from uuid import uuid4
from communication import services
from provenance import reference_sources, verified_investigate

def main():
    p=argparse.ArgumentParser(); p.add_argument('case',nargs='?',default='P003'); p.add_argument('--live',action='store_true'); p.add_argument('--mcp',action='store_true'); p.add_argument('--model',default='qwen3:4b-instruct'); args=p.parse_args()
    if args.live:
        from langchain_ollama import ChatOllama
        from live_agents import make_worker, build_graph
        model=ChatOllama(model=args.model,base_url='http://127.0.0.1:11434',temperature=0,num_ctx=4096)
        with services(make_worker(model,args.mcp),case_scope=args.case) as endpoints, reference_sources(args.case) as sources:
            app=build_graph(model,endpoints,sources)
            result=app.invoke({'case_id':args.case},{'configurable':{'thread_id':uuid4().hex}})
    else:
        with services(case_scope=args.case) as endpoints, reference_sources(args.case) as sources:
            result=verified_investigate(endpoints,args.case,sources)
    print(json.dumps(result,indent=2,default=str))
if __name__=='__main__': main()
