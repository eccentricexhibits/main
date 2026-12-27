"""NASA's .glb spacecraft, unpacked for the renderer: node tree, Draco meshes, materials, textures.  models.py hst_a jwst_a shuttle_a shuttle_d emu ..."""
import os as _o; ROOT = _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))); _o.chdir(_o.environ.get("FL_WORK") or ROOT+"/work")      # everything below is relative to the work folder
import json,struct,sys,pickle,numpy as np,DracoPy,os
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}; NC={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}
def q2m(q): x,y,z,w=q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def load(path):
    b=open(path,"rb").read(); n=struct.unpack("<I",b[12:16])[0]; j=json.loads(b[20:20+n]); bn=b[20+n+8:]; bv=j["bufferViews"]
    def view(i): v=bv[i]; o=v.get("byteOffset",0); return bn[o:o+v["byteLength"]]
    def acc(i):
        a=j["accessors"][i]; t=CT[a["componentType"]]; c=NC[a["type"]]; v=bv[a["bufferView"]]; raw=view(a["bufferView"])[a.get("byteOffset",0):]; st=v.get("byteStride",0); sz=np.dtype(t).itemsize*c
        if st and st!=sz: r=np.frombuffer(raw,np.uint8)[:st*(a["count"]-1)+sz]; r=np.lib.stride_tricks.as_strided(r,(a["count"],sz),(st,1)).copy(); x=np.frombuffer(r.tobytes(),t).reshape(-1,c)
        else: x=np.frombuffer(raw,t,a["count"]*c).reshape(-1,c)
        return x.astype(np.float32)/np.iinfo(t).max if a.get("normalized") else x
    out=[]
    def walk(i,M,anc):
        nd=j["nodes"][i]; L=np.eye(4)
        if "matrix" in nd: L=np.array(nd["matrix"],float).reshape(4,4).T
        else:
            L[:3,:3]=q2m(nd.get("rotation",[0,0,0,1]))*np.array(nd.get("scale",[1,1,1])); L[:3,3]=nd.get("translation",[0,0,0])
        T=M@L; nm=nd.get("name",f"n{i}")
        if "mesh" in nd:
            m=j["meshes"][nd["mesh"]]
            for k,p in enumerate(m["primitives"]):
                d=p.get("extensions",{}).get("KHR_draco_mesh_compression"); uv=None
                if d:
                    g=DracoPy.decode(view(d["bufferView"])); v=np.asarray(g.points,np.float64).reshape(-1,3); f=np.asarray(g.faces,np.int64).reshape(-1,3); nn=np.asarray(g.normals).reshape(-1,3) if g.normals is not None and len(g.normals) else None; uv=np.asarray(g.tex_coord).reshape(-1,2) if g.tex_coord is not None and len(g.tex_coord) else None
                    a=j["accessors"][p["attributes"]["POSITION"]]
                else: v=acc(p["attributes"]["POSITION"]).astype(float); f=acc(p["indices"]).reshape(-1,3).astype(np.int64); nn=acc(p["attributes"]["NORMAL"]) if "NORMAL" in p["attributes"] else None; uv=acc(p["attributes"]["TEXCOORD_0"]) if "TEXCOORD_0" in p["attributes"] else None
                if nn is None or len(nn)!=len(v):
                    nn=np.zeros_like(v); fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); [np.add.at(nn,f[:,q],fn) for q in range(3)]
                w=v@T[:3,:3].T+T[:3,3]; q=nn@np.linalg.inv(T[:3,:3]); q/=np.maximum(np.linalg.norm(q,axis=1,keepdims=True),1e-9)
                if np.linalg.det(T[:3,:3])<0: f=f[:,::-1]
                mt=j.get("materials",[])[p["material"]] if "material" in p else {}; pb=mt.get("pbrMetallicRoughness",{}); out.append(dict(name=nm,anc=anc,geom=m.get("name"),mat=mt.get("name","none"),col=np.array(pb.get("baseColorFactor",[.6,.6,.62,1])[:3])*255,vcol=None,texi=pb.get("baseColorTexture",{}).get("index"),metal=pb.get("metallicFactor"),rough=pb.get("roughnessFactor"),v=w.astype(np.float32),n=q.astype(np.float32),uv=uv,f=f.astype(np.int32)))
        for c in nd.get("children",[]): walk(c,T,anc+(nm,))
    for r in j["scenes"][j.get("scene",0)]["nodes"]: walk(r,np.eye(4),())
    tx=[]
    for t in j.get("textures",[]):
        s=t.get("source",t.get("extensions",{}).get("EXT_texture_webp",{}).get("source")); im=j["images"][s]; tx.append(bytes(view(im["bufferView"])) if "bufferView" in im else None)
    return out,tx
if __name__=="__main__":
    for k in sys.argv[1:]:
        o,tx=load(f"assets/models/{k}.glb"); pickle.dump(o,open(f"assets/models/{k}.pkl","wb")); lo=np.min([p["v"].min(0) for p in o],0); hi=np.max([p["v"].max(0) for p in o],0); print(k,len(o),"parts",sum(len(p["f"]) for p in o),"tris",lo.round(2),hi.round(2),"textures",len(tx))
        os.makedirs(f"assets/models/tex_{k}",exist_ok=True); [open(f"assets/models/tex_{k}/{i}.img","wb").write(t) for i,t in enumerate(tx) if t]
