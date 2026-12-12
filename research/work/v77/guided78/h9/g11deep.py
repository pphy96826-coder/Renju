from inspect_donor import *
target=start('I8 G10 G9 J10 K11 H10 F10')
source=mkey(target)
def apply(file,nm):
    transplant(file,nm,target,siblings=True)
    if (BASE/(nm+'.json.gz')).exists():return
    miss=read(BASE/(nm+'-holes.json.gz'))
    if len(miss)<18:
        repair_all(nm,file)
        extras=[nm+'-secondary']if (BASE/(nm+'-secondary.json.gz')).exists()else []
        tidy(nm,extras,True)
if __name__=='__main__':
    f=OUT/('xi8G11deep.json.gz'if len(sys.argv)<2 else sys.argv[1])
    print('source',seq(source),'target',seq(target))
    apply(f,'sqF10deep')
