#version 330
uniform mat3 rays;
out vec3 ray;
void main(){
    vec2 p=vec2(gl_VertexID==1?3:-1,gl_VertexID==2?3:-1);
    gl_Position=vec4(p,.99995,1);
    ray=rays*vec3(p,-1);
}
