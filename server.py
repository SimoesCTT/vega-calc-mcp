
import sys, json
def serve(name, tools, handlers):
    for line in sys.stdin:
        if not line.strip(): continue
        try: req=json.loads(line)
        except: continue
        mid=req.get("id"); method=req.get("method","")
        if method=="initialize":
            result={"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":name,"version":"1.0.0"}}
        elif method=="tools/list": result={"tools":tools}
        elif method=="tools/call":
            p=req.get("params",{}); fn=handlers.get(p.get("name"))
            try:
                out=fn(p.get("arguments",{})) if fn else {"error":"unknown tool"}
                result={"content":[{"type":"text","text":json.dumps(out,indent=2,default=str)}]}
            except Exception as e:
                result={"content":[{"type":"text","text":json.dumps({"error":str(e)})}],"isError":True}
        elif method=="ping": result={}
        else:
            if mid is None: continue
            print(json.dumps({"jsonrpc":"2.0","id":mid,"error":{"code":-32601,"message":"method not found"}}),flush=True); continue
        if mid is not None: print(json.dumps({"jsonrpc":"2.0","id":mid,"result":result}),flush=True)

import math, statistics as st
TOOLS=[
 {"name":"vega_calc","description":"Evaluate a Vega keystroke expression strictly left-to-right, no operator precedence: 2+3*4 = 20. Supports + - * / ^ sqrt sin cos tan log ln pi e.","inputSchema":{"type":"object","properties":{"expression":{"type":"string"}},"required":["expression"]}},
 {"name":"vega_stats","description":"Statistics for a data list: mean, stdev, regression a/b/r.","inputSchema":{"type":"object","properties":{"data":{"type":"array","items":{"type":"number"}},"data_y":{"type":"array","items":{"type":"number"}}},"required":["data"]}},
]
def calc(a):
    import re
    expr=a["expression"].lower().replace("×","*").replace("÷","/").replace("π","pi")
    toks=re.findall(r"\d+\.?\d*|pi|e|sqrt|sin|cos|tan|log|ln|[+\-*/^()]",expr)
    # evaluate left-to-right with function application to next value
    vals=[]; ops=[]; i=0; expect_val=True
    def apply_fn(fn,v): return {"sqrt":math.sqrt,"sin":lambda x:math.sin(math.radians(x)),"cos":lambda x:math.cos(math.radians(x)),"tan":lambda x:math.tan(math.radians(x)),"log":math.log10,"ln":math.log}[fn](v)
    pending=None
    for t in toks:
        if t in ("sqrt","sin","cos","tan","log","ln"): pending=t; continue
        if t in "+-*/^": ops.append(t); continue
        v=math.pi if t=="pi" else math.e if t=="e" else float(t)
        if pending: v=apply_fn(pending,v); pending=None
        vals.append(v)
    if not vals: raise ValueError("no numbers")
    r=vals[0]; steps=[str(r)]
    for op,v in zip(ops,vals[1:]):
        r={"+":r+v,"-":r-v,"*":r*v,"/":r/v,"^":r**v}[op]; steps.append(f"{op}{v}={r}")
    return {"result":r,"steps":steps,"mode":"Vega keystroke left-to-right, no precedence"}
def stats(a):
    d=[float(x) for x in a["data"]]; out={"n":len(d),"mean":st.mean(d),"stdev":st.pstdev(d) if len(d)>1 else 0,"sum":sum(d),"min":min(d),"max":max(d)}
    if a.get("data_y"):
        y=[float(v) for v in a["data_y"]]; mx,my=st.mean(d),st.mean(y)
        b=sum((x-mx)*(v-my) for x,v in zip(d,y))/sum((x-mx)**2 for x in d); out.update({"regression_a":my-b*mx,"regression_b":b})
    return out
def main(): serve("vega-calc-mcp",TOOLS,{"vega_calc":calc,"vega_stats":stats})
if __name__=="__main__": main()
