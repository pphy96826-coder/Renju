from drive74 import *
def details(references,i):
    if not references:return references,{}
    groups={}
    for h,items in read(D74/('donors%03d.json'%i)):
        k=rt(bytes.fromhex(h))
        groups[k]=[(b,kind) for b,kind,*_ in items]
    return references,groups
