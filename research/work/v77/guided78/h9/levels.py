from retreat9 import *
def deeper(lines,name):
    acts=[]
    for z in lines:
        a=start(z)
        if reply_mask(a)is not None:acts.append(a)
    run(acts,name)
if __name__=='__main__':
    deeper(['G7 I8 I7 J8 K8 K7','G7 I8 I7 J8 K8 H10 K7 I11','G7 I8 I7 J8 K8 H10 G11 K7','J10 J8 I7 K7 H10 I8','J10 J8 I7 K7 L6 I8','J10 J8 I7 K7 L6 G8','G7 I8 J8 I7 I10 K5','G7 I8 J8 I7 I10 J6 K5 J11'],'intermediate')
