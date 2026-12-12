from transplant import *
if __name__=='__main__':
    who=sys.argv[1]if len(sys.argv)>1 else 'F10'
    s=start('I8 G10 '+who)
    target=mkey(s)
    path=OUT/('xi8'+who+'full.json.gz')
    key='sq'+cell(target[-1])
    print('mirror',seq(s),seq(target))
    transplant(path,key,target,siblings=True)
