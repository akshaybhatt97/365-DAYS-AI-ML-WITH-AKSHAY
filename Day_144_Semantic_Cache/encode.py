"""Rebuild query vectors locally with ONNX Runtime. No prompts go to the model host."""
from cases import CASES, BASE
import hashlib, json, os, urllib.request
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

HOST='https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/main/'
FILES={'tokenizer.json':'be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037','onnx/model_quint8_avx2.onnx':'b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21'}

def get(name):
    folder=Path(os.getenv('MODEL_HOME',str(BASE/'.model')))
    folder.mkdir(exist_ok=True)
    path=folder/name.split('/')[-1]
    if not path.exists():
        urllib.request.urlretrieve(HOST+name,path)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=FILES[name]:
        raise ValueError('Unexpected model file. Verify version before rebuilding.')
    return str(path)

def encode():
    tokenizer=Tokenizer.from_file(get('tokenizer.json'))
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=2
    model=ort.InferenceSession(get('onnx/model_quint8_avx2.onnx'),opts,providers=['CPUExecutionProvider'])
    texts=sorted({c[k] for c in CASES for k in ('first','second')})
    vectors={}
    for text in texts:
        encoded=tokenizer.encode(text)
        values={'input_ids':encoded.ids,'attention_mask':encoded.attention_mask,'token_type_ids':encoded.type_ids}
        feed={i.name:np.array([values[i.name]],dtype=np.int64) for i in model.get_inputs()}
        hidden=model.run(None,feed)[0][0]
        pooled=np.average(hidden,axis=0,weights=encoded.attention_mask)
        assert pooled.shape==(384,)
        vectors[text]=(pooled/np.linalg.norm(pooled)).tolist()
    (BASE/'vectors.json').write_text(json.dumps(vectors))
    print('Encoded',len(vectors),'queries')

from pathlib import Path
if __name__=='__main__':
    encode()
