#include <cmath>
#include <cstdint>
#include <algorithm>
#include <cstddef>
struct V{float x,y,z;}; static inline V sub(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};} static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} static inline V mad(V a,V b,float t){return{a.x+b.x*t,a.y+b.y*t,a.z+b.z*t};}
static inline V tr(const float*m,const float*p){return{m[0]*p[0]+m[1]*p[1]+m[2]*p[2]+m[3],m[4]*p[0]+m[5]*p[1]+m[6]*p[2]+m[7],m[8]*p[0]+m[9]*p[1]+m[10]*p[2]+m[11]};}
static float d2(V a,V b,V c){ V o{0,0,0},ab=sub(b,a),ac=sub(c,a),ap=sub(o,a); float d1=dot(ab,ap),d2=dot(ac,ap); if(d1<=0&&d2<=0)return dot(a,a); V bp=sub(o,b); float d3=dot(ab,bp),d4=dot(ac,bp); if(d3>=0&&d4<=d3)return dot(b,b); float vc=d1*d4-d3*d2; if(vc<=0&&d1>=0&&d3<=0){V p=mad(a,ab,d1/(d1-d3));return dot(p,p);} V cp=sub(o,c); float d5=dot(ab,cp),d6=dot(ac,cp); if(d6>=0&&d5<=d6)return dot(c,c); float vb=d5*d2-d1*d6; if(vb<=0&&d2>=0&&d6<=0){V p=mad(a,ac,d2/(d2-d6));return dot(p,p);} float va=d3*d6-d5*d4; if(va<=0&&(d4-d3)>=0&&(d5-d6)>=0){V p=mad(b,sub(c,b),(d4-d3)/((d4-d3)+(d5-d6)));return dot(p,p);} float q=1/(va+vb+vc); V p=mad(mad(a,ab,vb*q),ac,vc*q); return dot(p,p);}
extern "C" void near_(const float*P,const int32_t*I,const int32_t*pb,int n,const float*xf,const int32_t*vis,float*out){ float best=1e30f; int bi=-1;
  #pragma omp parallel for schedule(dynamic,1)
  for(int o=0;o<n;o++){ if(!vis[o])continue; float b=1e30f; const float*m=xf+12*o; for(int t=pb[o];t<pb[o+1];t++){ V A=tr(m,P+3*(size_t)I[3*t]),B=tr(m,P+3*(size_t)I[3*t+1]),C=tr(m,P+3*(size_t)I[3*t+2]); b=std::min(b,d2(A,B,C)); }
    #pragma omp critical
    { if(b<best){best=b;bi=o;} } }
  out[0]=std::sqrt(best); out[1]=(float)bi; }
