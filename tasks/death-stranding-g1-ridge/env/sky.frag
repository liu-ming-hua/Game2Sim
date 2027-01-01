#version 330
uniform sampler2D horizon;
in vec3 ray;
layout(location=0) out vec3 rgb;
layout(location=1) out float depth;
void main(){
    vec3 r=normalize(ray);
    vec2 uv=vec2(.5-atan(r.y,r.x)/6.283185,.5-asin(r.z)/3.141593);
    rgb=texture(horizon,uv).rgb;
    depth=120.;
}
