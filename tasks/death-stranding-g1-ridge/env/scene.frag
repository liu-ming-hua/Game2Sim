#version 330
in vec3 position,albedo,local;
flat in int surface;
uniform vec3 eye;
uniform sampler2DArray maps;
uniform sampler2DShadow shade;
uniform mat4 shadow_matrix;
layout(location=0) out vec3 rgb;
layout(location=1) out float depth;

float sunlight(vec3 p){
    vec3 q=(shadow_matrix*vec4(p,1.)).xyz*.5+.5;
    float edge=max(abs(q.x-.5),abs(q.y-.5));
    if(edge>.49) return .6;
    float s=0.;
    for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++)
        s+=texture(shade,q+vec3(vec2(i,j)/1260.,-.00037));
    return mix(s/9.,.6,smoothstep(.4,.49,edge));
}

vec3 stone(vec3 p,vec3 n,float layer){
    vec3 w=pow(abs(n),vec3(4.));
    w/=w.x+w.y+w.z;
    return texture(maps,vec3(p.yz,layer)).rgb*w.x+
           texture(maps,vec3(p.xz,layer)).rgb*w.y+
           texture(maps,vec3(p.xy,layer)).rgb*w.z;
}

void main(){
    depth=1./gl_FragCoord.w;
    vec3 p=position;
    vec3 n=normalize(cross(dFdx(p),dFdy(p)));
    vec3 c=albedo;
    vec3 v=normalize(eye-p);
    vec3 sun=normalize(vec3(-.76,-.35,.66));
    float spec=.025;
    if(surface==1) {
        c=stone(p/2.67,n,0.)*vec3(1.09,1.08,1.11);
        float edge=smoothstep(1.39,2.06,abs(p.y)+.10*sin(p.x*4.)+.06*sin(p.x*12.));
        c=mix(c,texture(maps,vec3(p.xy/3.,3.)).rgb*1.31,edge);
        spec=0.;
    }else if(surface==2){
        c*=stone(p/1.84,n,1.);
    }else if(surface==3){
        c*=mix(texture(maps,vec3(p.xy/4.,3.)).rgb,stone(p/4.,n,2.),.46);
    }else if(surface==5){
        vec2 board=local.xy*vec2(1.,6.);
        c=texture(maps,vec3(board*.48,4.)).rgb*1.47;
        float line=abs(fract(local.y/.148)-.5);
        c*=smoothstep(.0,.026,line)*.64+.36;
        if(abs(local.y)>.316 && n.z<.4)c=vec3(.14,.17,.18);
    }else if(surface==6){
        float ripple=texture(maps,vec3(p.xy*vec2(.86,.38),1.)).r;
        c=mix(vec3(.04,.23,.26),vec3(.78,.89,.92),smoothstep(.52,.75,ripple+.8*(p.z+.59)));
        spec=.39;
    }else if(surface==9){
        c=vec3(.05,.87,.93);
    }else if(surface==0){
        float wear=texture(maps,vec3((local.xy+local.z*vec2(.71,.4))*3.3,1.)).r;
        c*=.89+.19*wear;
        spec=.11;
    }
    float direct=sunlight(p+n*.004);
    float diffuse=max(dot(n,sun),0.);
    float gloss=spec*pow(max(dot(n,normalize(v+sun)),0.),34.);
    vec3 fill=vec3(.67,.70,.76)*(.87+.16*n.z);
    vec3 light=fill+vec3(.54,.46,.34)*diffuse*direct;
    if(surface==7 || surface==8)light=vec3(.70+.39*diffuse*direct);
    vec3 lit=c*light+gloss*direct;
    if(surface==0 && max(albedo.r,max(albedo.g,albedo.b))<.48){
        // Powder-coated frames collect road dust along their lower edges.
        float grit=texture(maps,vec3((p.xy+p.z*vec2(.71,1.))*.7,1.)).r;
        lit*=.75+grit*.46;
        lit=mix(lit,vec3(.24,.20,.15),.44*(1.-smoothstep(.0,.38,p.z))*grit);
    }
    float mist=1.-exp(-.035*max(0.,distance(eye,p)-4.));
    rgb=mix(lit,vec3(.69,.735,.765),mist);
}
