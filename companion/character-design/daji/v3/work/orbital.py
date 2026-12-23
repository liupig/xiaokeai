# Sculpt the bony orbit and the bridge to the ear. All pieces follow the skull, behind the mobile lids.
for side in (-1,1):
 gem('02 Face·Orbit','White',(.378*side,20.459,-.922),(.154,.137,.188),23,S=28,H=18)
 gem('02 Face·Tragus','Skin',(.895*side,20.191,-.104),(.064,.102,.063),23,S=15,H=11)
 line('02 Face·Antihelix','Skin',[(side*.955,20.469,-.132),(side*.997,20.346,-.153),(side*.941,20.235,-.163),(side*.973,20.137,-.137)],[.004,.021,.018,.005],23,L=19,S=7)
