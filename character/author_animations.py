"""Author reusable character performances on the Rigby2D skeletal rig.

The motion is authored as keyframed animation clips, not per-frame sine waves.
"""
import re
import rigby

def norm(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())

bones=list(rigby.bones())
by_name={norm(b.name):b for b in bones}
print("RIG_BONES="+", ".join(b.name for b in bones))

def find(*parts):
    wanted=[norm(x) for x in parts]
    for key,b in by_name.items():
        if any(w in key for w in wanted):
            return b
    return None

def key(b, channel, values, times, anim, curve="ease_in_out"):
    if b is None: return
    for t,v in zip(times,values):
        b.key(channel,v,time=t,animation=anim.name,curve=curve)

root=find("root")
pelvis=find("pelvis","hips","hip")
torso=find("torso","chest","body")
head=find("head","face")
upper_l=find("upperarml","arml","leftupperarm")
fore_l=find("forearml","forearml","leftforearm")
upper_r=find("upperarmr","armr","rightupperarm")
fore_r=find("forearmr","rightforearm")
thigh_l=find("thighl","legl","leftthigh")
shin_l=find("shinl","leftshin")
foot_l=find("footl","leftfoot")
thigh_r=find("thighr","legr","rightthigh")
shin_r=find("shinr","rightshin")
foot_r=find("footr","rightfoot")

# AutoRig may add IK constraints. The clips below are authored as FK keys so the
# animator has deterministic control over every joint; the rig and IK setup remain.
for c in rigby.constraints():
    if getattr(c,"type",None)=="ik":
        try: c.mix=0
        except Exception: pass

# IDLE: planted feet, overlapping chest/head breathing and small balance shifts.
a=rigby.add_animation("idle",2.4)
T=[0,.6,1.2,1.8,2.4]
key(pelvis,"translate",[(0,0),(0,2),(0,0),(0,-1),(0,0)],T,a)
key(torso,"rotate",[0,-2,0,1,0],T,a)
key(head,"rotate",[0,2,0,-1,0],T,a)
key(upper_l,"rotate",[0,2,0,-1,0],T,a)
key(upper_r,"rotate",[0,-2,0,1,0],T,a)

# WALK: authored contact / down / passing / up / contact cycle, opposite arm swing.
a=rigby.add_animation("walk",1.0)
T=[0,.25,.5,.75,1.0]
key(pelvis,"translate",[(0,0),(0,-9),(0,0),(0,7),(0,0)],T,a,"linear")
key(pelvis,"rotate",[0,1.5,0,-1.5,0],T,a,"linear")
key(thigh_l,"rotate",[24,-17,-24,17,24],T,a,"linear")
key(thigh_r,"rotate",[-24,17,24,-17,-24],T,a,"linear")
key(shin_l,"rotate",[-4,26,4,-12,-4],T,a,"linear")
key(shin_r,"rotate",[4,-12,-4,26,4],T,a,"linear")
key(foot_l,"rotate",[0,-10,0,7,0],T,a,"linear")
key(foot_r,"rotate",[0,7,0,-10,0],T,a,"linear")
key(upper_l,"rotate",[-22,17,22,-17,-22],T,a,"linear")
key(upper_r,"rotate",[22,-17,-22,17,22],T,a,"linear")
key(fore_l,"rotate",[-8,-18,-8,5,-8],T,a,"linear")
key(fore_r,"rotate",[5,-8,-18,-8,5],T,a,"linear")
key(torso,"rotate",[2,-1,-2,1,2],T,a,"linear")
key(head,"rotate",[-1,1,-1,1,-1],T,a,"linear")

# TALK: breathing, head nods, shoulder movement and conversational hand gestures.
a=rigby.add_animation("talk",2.0)
T=[0,.25,.5,.75,1,1.25,1.5,1.75,2]
key(pelvis,"translate",[(0,0),(0,1),(0,0),(0,-1),(0,0),(0,1),(0,0),(0,-1),(0,0)],T,a)
key(torso,"rotate",[0,-2,1,-3,0,2,-1,2,0],T,a)
key(head,"rotate",[0,5,1,-4,0,4,-1,-3,0],T,a)
key(upper_l,"rotate",[0,-10,-18,-5,0,8,14,4,0],T,a)
key(upper_r,"rotate",[0,12,22,8,0,-8,-16,-5,0],T,a)
key(fore_l,"rotate",[0,-12,-24,-8,0,8,18,5,0],T,a)
key(fore_r,"rotate",[0,14,26,8,0,-10,-20,-5,0],T,a)

# POINT: weight shift and a held pointing arm, then a controlled recovery.
a=rigby.add_animation("point",1.6)
T=[0,.2,.45,1.15,1.4,1.6]
key(pelvis,"translate",[(0,0),(0,-4),(8,-7),(8,-7),(2,-2),(0,0)],T,a)
key(torso,"rotate",[0,-3,-8,-8,-4,0],T,a)
key(head,"rotate",[0,4,8,8,3,0],T,a)
key(upper_r,"rotate",[0,-18,-62,-62,-28,0],T,a)
key(fore_r,"rotate",[0,-12,-28,-28,-12,0],T,a)
key(upper_l,"rotate",[0,8,18,18,6,0],T,a)

# REACT: surprise recoil, arms rise, settle back to stance.
a=rigby.add_animation("react",1.35)
T=[0,.12,.28,.52,.9,1.15,1.35]
key(pelvis,"translate",[(0,0),(0,-8),(0,-15),(0,-6),(0,3),(0,1),(0,0)],T,a)
key(torso,"rotate",[0,5,13,7,-4,-2,0],T,a)
key(head,"rotate",[0,-5,-13,6,3,1,0],T,a)
key(upper_l,"rotate",[0,12,48,38,8,2,0],T,a)
key(upper_r,"rotate",[0,-12,-48,-38,-8,-2,0],T,a)
key(fore_l,"rotate",[0,-8,-24,-12,0,0,0],T,a)
key(fore_r,"rotate",[0,8,24,12,0,0,0],T,a)

# RANT: faster but still authored overlapping gestures, not procedural jitter.
a=rigby.add_animation("rant",1.8)
T=[0,.2,.4,.6,.8,1.0,1.2,1.4,1.6,1.8]
key(pelvis,"translate",[(0,0),(0,-3),(0,1),(0,-4),(0,1),(0,-3),(0,1),(0,-4),(0,1),(0,0)],T,a)
key(torso,"rotate",[0,-4,5,-6,4,-5,5,-4,3,0],T,a)
key(head,"rotate",[0,6,-4,8,-6,7,-4,5,-2,0],T,a)
key(upper_l,"rotate",[0,-15,28,-12,30,-15,25,-10,12,0],T,a)
key(upper_r,"rotate",[0,18,-26,15,-30,18,-24,12,-10,0],T,a)
key(fore_l,"rotate",[0,-15,-26,-10,-28,-12,-24,-8,-10,0],T,a)
key(fore_r,"rotate",[0,15,26,10,28,12,24,8,10,0],T,a)

print("AUTHORED_CLIPS=idle,walk,talk,point,react,rant")
