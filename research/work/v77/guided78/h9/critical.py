from transplant import *
if __name__=='__main__':
    for who,dst in [('F6','K11'),('J7','J7'),('G10','G10')]:
        path=OUT/('x'+who+'.json.gz')
        if not path.exists():continue
        target=start('G7 J10 I8 I10 '+dst)
        transplant(path,'critical'+dst,target,pt('J7')if who=='G10'else None,heal=True)
