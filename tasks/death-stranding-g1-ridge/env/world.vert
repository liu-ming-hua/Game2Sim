#version 330
in vec4 point,paint;
uniform sampler2D poses;
uniform mat4 transform;
out vec3 position,albedo,local;
flat out int surface;
void main(){
    int id=int(point.w);
    vec4 v=vec4(point.xyz,1.);
    surface=int(paint.a);
    local=position=v.xyz;
    albedo=paint.rgb;
    if(id>=0){
        vec4 tint=texelFetch(poses,ivec2(3,id),0);
        if(tint.a<0.1){gl_Position=vec4(2,2,2,1);return;}
        for(int i=0;i<3;i++) position[i]=dot(v,texelFetch(poses,ivec2(i,id),0));
        if(surface==0) albedo=tint.rgb;
    }
    gl_Position=transform*vec4(position,1.);
}
