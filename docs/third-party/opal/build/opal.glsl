  // Broad lights in view space and narrow highlights on the polished head.
  vec3 n=normalize(N);
  float pearl=smoothstep(.075,.195,C.r);
  float sun=dot(n,normalize(vec3(-.61,.74,.67)));
  float sky=dot(n,normalize(vec3(.78,.56,.3)));
  vec3 a=sqrt(C);
  vec3 color=a*(.49+.56*max(0.,sun)+.29*max(0.,sky)+.11*n.y);
  float velvet=pow(max(0.,dot(n,normalize(vec3(-.38,.65,.74)))),11.);
  float key=pow(max(0.,dot(n,normalize(vec3(-.24,.44,.88)))),42.);
  float secondary=pow(max(0.,dot(n,normalize(vec3(.44,.28,.86)))),24.);
  float fres=pow(clamp(1.-n.z,0.,1.),2.45);
  float honey=pow(max(0.,dot(n,normalize(vec3(-.73,.66,.06)))),8.);
  float ice=pow(max(0.,dot(n,normalize(vec3(.90,.49,.02)))),6.);
  color+=vec3(.13,.113,.228)*velvet+vec3(.13,.16,.185)*secondary;
  color+=vec3(.31,.27,.21)*key*(.24+.76*pearl);
  color+=vec3(.865,.527,.202)*honey+vec3(.117,.54,.88)*ice;
  color+=fres*(vec3(.286,.348,.602)+vec3(.28,.18,.03)*max(0.,-n.x))*(.80+.28*n.y);
  // Flecks stay anchored to the surface as the camera moves.
  vec3 cell=floor(P*155.);
  vec3 s=fract(cell*.1031);
  s+=dot(s,s.yzx+33.33);
  float speck=fract((s.x+s.y)*s.z);
  float d=length(fract(P*155.)-vec3(.5));
  color+=smoothstep(.987,1.,speck)*(1.-smoothstep(.08,.34,d))*
         vec3(.42,.49,.75)*(.4+.6*max(0.,sun));
  color=mix(color,a*.87+vec3(.026,.043,.08),trim*.89);
  color=mix(a*.72,color,smoothstep(.016,.037,C.r+.06*trim));
