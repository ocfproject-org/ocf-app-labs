// SPDX-License-Identifier: Apache-2.0
// Original offline procedural cosmic plates for OCF. No input images.
// Build with c++ -std=c++17 -O3 -ffast-math cosmic-textures.cpp -o make-skies
// ./make-skies 1280
// for name in stars nebula lightTunnel; do magick "$name.ppm" -quality 94 "$name.webp"; done
#include <cmath>
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <fstream>
#include <random>
#include <string>
#include <vector>
using namespace std;

struct RGB {
  double r,g,b;
  RGB operator+(RGB d) const {return {r+d.r,g+d.g,b+d.b};}
  RGB operator*(double s) const {return {r*s,g*s,b*s};}
  RGB& operator+=(RGB d){ r+=d.r;g+=d.g;b+=d.b;return *this; }
};
double square(double n){return n*n;}
double saturate(double n){return clamp(n,0.,1.);}
double smooth(double n){n=saturate(n);return n*n*(3-2*n);}
double bell(double n){return exp(-n*n);}
double lerp(double a,double b,double t){return a+t*(b-a);}
RGB mix(RGB a,RGB b,double t){return a*(1-t)+b*t;}
double grad(int x,int y,double u,double v) {
  uint32_t n=uint32_t(x)*1376312589u + uint32_t(y)*46461527u;
  n=(n^(n>>16))*2654435761u; n=(n^(n>>16))*1664525u;
  switch(n>>29){
    case 0:return u;case 1:return -u;
    case 2:return v;case 3:return -v;
    case 4:return .7071*(u+v);case 5:return .7071*(u-v);
    case 6:return .7071*(v-u);default:return -.7071*(v+u);
  }
}
double fade(double x){return x*x*x*(x*(x*6.-15.)+10.);}
double noise(double x,double y) {
  const int i=int(floor(x)),j=int(floor(y));
  const double u=x-i,v=y-j,a=fade(u);
  return 1.54*lerp(lerp(grad(i,j,u,v),grad(i+1,j,u-1,v),a),
                   lerp(grad(i,j+1,u,v-1),grad(i+1,j+1,u-1,v-1),a),fade(v));
}
double fractal(double x,double y,int levels=7,double falloff=.57) {
  double s=0,a=1;
  for(int k=0;k<levels;k++){
    s+=noise(x,y)*a;
    const double oldX=x;
    x=1.62*x-1.22*y+16.13;y=1.22*oldX+1.62*y-12.35;
    a*=falloff;
  }
  return s;
}
struct Sky {
  RGB light;
  double stars;
};
Sky galaxy(double x,double y){
  const double u=.768*x-.640*y+.062,v=.640*x+.768*y-.013;
  const double r=sqrt(u*u+v*v*9.2+.0008);
  const double a=atan2(v*3.04,u);
  const double twist=2.1*log(.17+r);
  const double w=u*cos(twist)+v*3.32*sin(twist), z=-u*sin(twist)+v*3.32*cos(twist);
  const double t=.57*fractal(4*w,4*z,6,.54)+.46*fractal(6*u+2,12*v-6,7,.53);
  const double gas=fractal(6.3*u+.21*t,17*v-.38*t,6,.63);
  const double lanes=cos(2*a-1.8*twist-.7*gas+.56*t);
  const double fine=fractal(u*22+.45*gas,v*47+t,5,.58);
  const double cloud=fractal(u*2.5+4.1,v*3.1+6.2,8,.61);
  const double spiral=exp(-2.65*abs(v))*bell(.71*r);
  const double dust=fractal(8.2*u+t*.55,37*v+gas*1.3,6,.60);
  const double nearSide=smooth(.48+(v+.15*t)*4);
  double extinction=.92- (.40+.34*nearSide)*smooth(.70*gas+1.02*dust+.15+.3*lanes);
  extinction *= 1.-.73*bell((v+.022*sin(10*u)+.021*t+.011*cloud-.056)/.042)*smooth(.76+t*.2+dust);
  const double disc=(.64+.36*lanes)*(1+.25*fine+.5*t+.4*gas);
  const double core=bell(r*4.3)+.62*bell(r*2.2)+.56*bell(r*9.);
  const double hot=bell(sqrt(u*u+v*v*2)*34);
  const double filament=pow(max(0.,1+t+.35*fine+gas*.4),2.5)*smooth(.9-lanes);
  RGB c=RGB{4,9,24};
  c+=mix({13,24,63},{58,15,68},smooth(.45-.54*u+cloud*.52))*(.40+.37*cloud)*bell(1.4*v);
  c+=RGB{23,82,129}*(.68+.38*cloud+.2*gas)*bell(3.1*v)*(.4+.4*t)*extinction;
  c+=mix({65,127,198},{191,127,119},smooth(.70-r*1.25+.35*u))*(spiral*disc*extinction);
  c+=mix({92,135,198},{251,134,72},smooth(.3+v*1.2+t*.5))*filament*spiral*.24*extinction;
  c+=RGB{223,147,77}*core*extinction;
  const double patches = fractal(x*7+4, y*7-9,7,.64);
  c+=RGB{232,67,92}*spiral*smooth(.18+patches*1.40)*smooth(.53+fine*.93)*extinction*.91;
  c+=RGB{44,129,178}*spiral*smooth(.13-patches*1.32)*smooth(1+gas)*extinction*.91;
  c+=RGB{116,58,77}*spiral*bell(5*v)*smooth(.23+gas*.65)*extinction;
  c+=RGB{200,179,159}*hot*extinction;
  c+=RGB{108,199,220}*spiral*smooth((dust-.31)*2.2)*(1.-nearSide)*.27;
  return {c,.11+spiral*(.38+1.8*disc)*extinction+.4*core};
}

Sky cloud(double x,double y){
  const double u=.89*x+.45*y, v=.89*y-.45*x;
  const double q=fractal(2.2*u+2,2.2*v-1,7,.50);
  const double t=fractal(1.81*u+15,2.15*v+19,7,.55);
  const double w=u+.136*q-.043*t, z=v+.14*t-.093*q;
  const double rad=sqrt(square(w*1.12+.05)+square(z*.72-.035));
  const double b=fractal(w*4,z*4,8,.64);
  const double grit=fractal(24*u+q,24*v+t,6,.6);
  const double rim=rad+.069*b+.027*grit;
  const double edge=abs(rim-.41);
  const double smoke=smooth(.23+.69*b+q*.4+.27*grit);
  const double back=fractal(3*u-7,2*v-8,8,.60);
  const double arc=bell(edge*4.6)*(.67+.21*t+.24*grit+.3*b);
  const double fib=fractal(12*w+1.7*b,12*z+.5*q,5,.60);
  const double lobe=smooth(.57+1.12*u+.34*b-.45*t);
  const double veil=1-.73*smoke*smooth(.70+fib*.90);
  RGB c={6,7,26};
  c+=mix({20,45,118},{97,25,114},lobe)*(.45+.38*back+.21*q)*bell(.66*rad);
  c+=RGB{14,85,157}*bell(sqrt(x*x+y*y)*4)*(.43+.36*q+.23*grit);
  c+=mix({4,140,184},{144,48,113},lobe)*(arc*1.44*veil);
  c+=mix({54,179,201},{249,117,76},lobe)*bell(edge*9)*(.72+fib*.32)*veil;
  c+=mix({116,198,242},{251,151,84},lobe)*(.36+.2*fib)*bell(edge*26)*veil;
  c+=RGB{220,196,171}*(.28+.19*q+.14*grit)*bell(edge*67)*veil;
  c+=mix({50,80,207},{227,53,98},lobe)*.46*bell((rim-.67)*5.4)*(.49+q*.36+.32*grit)*veil;
  c+=RGB{45,27,96}*arc*bell((rim-.23)*15)*(.7+.4*fib);
  c=c*(1.-.47*smoke*smooth(.89+.66*fib));
  return {c*.87,.15+.29*arc+.12*back};
}
Sky tunnel(double x,double y){
  const double r=sqrt(x*x+y*y+.0001);
  const double a=atan2(y,x);
  const double phi=a-1.19*log(.07+r);
  const double q=sin(3*phi+.91*r), w=cos(phi), z=sin(phi);
  const double t=fractal(1.8*w+1.1*r,1.8*z+.61*r,7,.53);
  const double n=fractal(5.2*w+.92*r,5.2*z+1.3*r,6,.57);
  const double ridge=fractal(11*w+.51*t,11*z+.35*n,6,.58);
  const double p=.6+.28*t+.18*n+.12*ridge;
  const double k=q+.51*t+.12*n+.11*ridge;
  const double fall=exp(-1.94*r);
  const double f=bell(k*1.74)*p;
  const double pin=bell(k*6.9)*p;
  const double tone=smooth(.51+.53*sin(2*phi+.77)+.16*n);
  RGB c={5,8,25};
  c+=mix({37,81,181},{137,48,173},tone)*fall*(1.+.5*t+.27*n);
  c+=mix({28,173,232},{234,118,199},tone)*f*fall*2.03;
  c+=mix({105,189,225},{255,159,127},tone)*pin*fall*1.55;
  c+=mix({43,110,203},{174,58,160},tone)*bell((k-.63)*3.5)*fall*(.72+.27*t);
  c+=RGB{126,175,254}*bell(r*6.7);
  c+=RGB{243,215,172}*bell(r*13);
  c+=RGB{235,241,250}*bell(r*43);
  return {c,.18+f*.1};
}
unsigned char encode(double x){
  if(x>156)x=156+99*(1-exp((156-x)/99));
  return (unsigned char)clamp(x+.5,0.,255.);
}
void render(string name, Sky (*fun)(double,double), int side, unsigned seed){
  vector<RGB> sky(side*side);
  vector<double> density(side*side);
  for(int j=0;j<side;j++)for(int i=0;i<side;i++){
    auto sample=fun(2.*(i+.5)/side-1,2.*(j+.5)/side-1);
    sky[i+j*side]=sample.light;
    density[i+j*side]=sample.stars;
  }
  mt19937 gen(seed);
  auto randf=[&](){return gen()/4294967296.;};
  for(int i=0;i<155000;i++){
    double x=randf()*side, y=randf()*side;
    double d=density[int(x)+int(y)*side], l=randf();
    if(randf()>d)continue;
    RGB color=mix({.48,.68,1},{1,.8,.56},randf())*(.70+.30*min(d,1.));
    double mass=(34.+182*pow(l,4.))*clamp(d+.76,0.,1.2);
    const double k=side/1280.;
    for(int j=max(0,int(y)-2);j<min(side,int(y)+3);j++)
    for(int u=max(0,int(x)-2);u<min(side,int(x)+3);u++){
      double rr=square(x-u)+square(y-j);
      sky[u+j*side]+=color*(mass*exp(-rr*(3.6-1.93*l)/square(k)));
    }
  }
  ofstream out(name+".ppm",ios::binary);
  out<<"P6\n"<<side<<" "<<side<<"\n255\n";
  for(auto col:sky){
    double v=(randf()-.5)*3;
    unsigned char rgb[3]={encode(col.r+v),encode(col.g+v),encode(col.b+v)};
    out.write((char*)rgb,3);
  }
}
int main(int argc,char** argv){
  const int side=argc==2?atoi(argv[1]):1280;
  if(side<64||side>4096)return 1;
  render("stars",galaxy,side,1101);
  render("nebula",cloud,side,102);
  render("lightTunnel",tunnel,side,42);
}

