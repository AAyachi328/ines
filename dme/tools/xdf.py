"""Lecteur minimal d'XDF TunerPro (tables + constantes) sur un binaire. Évaluation sûre des équations."""
import ast, operator, struct, sys, json, xml.etree.ElementTree as ET
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.USub:operator.neg,ast.UAdd:operator.pos}
def safe_eval(eq,x):
    def ev(n):
        if isinstance(n,ast.Expression): return ev(n.body)
        if isinstance(n,ast.Constant) and isinstance(n.value,(int,float)): return n.value
        if isinstance(n,ast.Name) and n.id.upper()=='X': return x
        if isinstance(n,ast.BinOp) and type(n.op) in OPS: return OPS[type(n.op)](ev(n.left),ev(n.right))
        if isinstance(n,ast.UnaryOp) and type(n.op) in OPS: return OPS[type(n.op)](ev(n.operand))
        raise ValueError('unsupported equation: '+eq)
    return ev(ast.parse(eq.strip(),mode='eval'))
class XDF:
    def __init__(s,xdf,binf):
        s.bin=open(binf,'rb').read()
        s.root=ET.parse(xdf).getroot()
        s.byid={}; s.tables={}; s.consts={}
        for t in s.root.iter('XDFTABLE'):
            s.byid[int(t.get('uniqueid'),16)]=t; s.tables[t.findtext('title').strip()]=t
        for c in s.root.iter('XDFCONSTANT'):
            s.consts[c.findtext('title').strip()]=c
    def raw(s,ed,i):
        a=int(ed.get('mmedaddress'),16); bits=int(ed.get('mmedelementsizebits') or 8); fl=int(ed.get('mmedtypeflags') or '0',16)
        n=bits//8; off=a+i*n; b=s.bin[off:off+n]
        if len(b)<n: raise IndexError(hex(off))
        v=int.from_bytes(b,'little' if fl&2 else 'big', signed=bool(fl&1))
        return v
    def zvals(s,ax):
        ed=ax.find('EMBEDDEDDATA'); eq=ax.find('MATH').get('equation')
        rows=int(ed.get('mmedrowcount') or 1); cols=int(ed.get('mmedcolcount') or 1)
        fl=int(ed.get('mmedtypeflags') or '0',16)
        out=[[0]*cols for _ in range(rows)]
        for r in range(rows):
            for c in range(cols):
                i=(c*rows+r) if fl&4 else (r*cols+c)
                out[r][c]=round(safe_eval(eq,s.raw(ed,i)),4)
        return out
    def axis(s,t,aid,count):
        ax=[a for a in t.findall('XDFAXIS') if a.get('id')==aid][0]
        cnt=int(ax.findtext('indexcount') or count)
        ei=ax.find('embedinfo')
        if ei is not None and ei.get('type')=='3':
            lt=s.byid[int(ei.get('linkobjid'),16)]
            z=[a for a in lt.findall('XDFAXIS') if a.get('id')=='z'][0]
            v=s.zvals(z); flat=[x for r in v for x in r]
            eq=ax.find('MATH').get('equation')
            return [round(safe_eval(eq,x),4) for x in flat][:cnt]
        ed=ax.find('EMBEDDEDDATA')
        if ed is not None and ed.get('mmedaddress'):
            eq=ax.find('MATH').get('equation')
            return [round(safe_eval(eq,s.raw(ed,i)),4) for i in range(cnt)]
        labs=ax.findall('LABEL')
        if labs: return [l.get('value') for l in sorted(labs,key=lambda l:int(l.get('index')))]
        return list(range(cnt))
    def table(s,name):
        t=s.tables[name]; z=[a for a in t.findall('XDFAXIS') if a.get('id')=='z'][0]
        v=s.zvals(z); rows=len(v); cols=len(v[0])
        return {'name':name,'unit':z.findtext('units'),'x_unit':[a for a in t.findall('XDFAXIS') if a.get('id')=='x'][0].findtext('units'),
                'y_unit':[a for a in t.findall('XDFAXIS') if a.get('id')=='y'][0].findtext('units'),
                'x':s.axis(t,'x',cols),'y':s.axis(t,'y',rows),'z':v,'addr':z.find('EMBEDDEDDATA').get('mmedaddress'),'desc':t.findtext('description')}
    def const(s,name):
        c=s.consts[name]; ed=c.find('EMBEDDEDDATA')
        return {'name':name,'value':round(safe_eval(c.find('MATH').get('equation'),s.raw(ed,0)),4),'unit':c.findtext('units'),'addr':ed.get('mmedaddress')}

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description="Lit une table ou une constante d'un XDF TunerPro sur un binaire")
    p.add_argument('xdf');p.add_argument('bin');p.add_argument('name',nargs='?',help='nom exact (ex. ip_iga_ron_98_pl_ivvt__n__maf)')
    p.add_argument('--find',help='lister les noms contenant ce texte')
    a=p.parse_args(); x=XDF(a.xdf,a.bin)
    if a.find:
        for n in sorted(list(x.tables)+list(x.consts)):
            if a.find in n: print(n)
    elif a.name in x.consts: print(json.dumps(x.const(a.name),ensure_ascii=False))
    elif a.name in x.tables:
        t=x.table(a.name); print(a.name,'|',t['desc'],'| unité:',t['unit']); print('colonnes ('+str(t['x_unit'])+'):',t['x']); print('lignes ('+str(t['y_unit'])+'):')
        for y,r in zip(t['y'],t['z']): print(f'{y:>10}',' '.join(f'{v:9.3f}' for v in r))
    else: p.error('nom inconnu ; utilise --find')
