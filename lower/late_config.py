"""Shared candidate-width options for the optional late defense pass.
SPDX-License-Identifier: GPL-3.0-only
"""
def flags(p):
    p.add_argument('--late-width',type=int,default=0)
    p.add_argument('--late-k',type=int,default=7)
    p.add_argument('--late-virtual',action='store_true')
    p.add_argument('--survivors',help='candidate masks for exact real White decisions')
    return p
def settings(a):
    w=getattr(a,'late_width',0)
    cfg={}
    if getattr(a,'survivors',None):cfg['SURVIVORS']=str(a.survivors)
    if not w:return cfg
    if not 1<=w<=225 or not 2<=a.late_k<=17:raise ValueError('invalid late search options')
    return dict(**cfg,LATE_WIDTH=w,LATE_K=a.late_k,LATE_VIRTUAL=int(a.late_virtual))
