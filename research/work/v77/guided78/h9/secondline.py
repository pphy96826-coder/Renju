from pv import *
if __name__=='__main__':
    run([start('J10 J8 I7 K7 '+z)for z in ('H10 I8 K8 L6 M5 G8 F8','H10 I8 K8 G8 F8 L6 M5','L6 G8 I8 H10 G11','L6 G8 I8 G11 H10','L6 G8 F8 K8 I8 H10 G11','L6 G8 F8 H10 G11 K8 I8')for z in [z+' '+cell(b)for b in rank(start('J10 J8 I7 K7 '+z),Model()(start('J10 J8 I7 K7 '+z)),3)]],'double')
