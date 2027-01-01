#version 330
uniform sampler2D color,metric;
out vec3 rgb;
void main(){
    // Depth comparisons in opposite directions cancel on a planar slope.
    vec2 pixel=1./vec2(textureSize(color,0));
    vec2 uv=gl_FragCoord.xy*pixel;
    vec3 c=texture(color,uv).rgb;
    float z=texture(metric,uv).r;
    float occlusion=0.;
    for(int j=0;j<12;j++){
        float a=float(j)*2.4;
        vec2 delta=vec2(cos(a),sin(a))*(.012+.011*float(j))/max(z,1.)*vec2(pixel.x/pixel.y,1);
        float left=z-texture(metric,uv+delta).r;
        float right=z-texture(metric,uv-delta).r;
        float scale=.045+.017*float(j);
        vec2 diff=vec2(left,right)/scale;
        vec2 weight=smoothstep(vec2(.04),vec2(.45),diff)*(1.-smoothstep(vec2(.76),vec2(2.),diff));
        occlusion+=min(1.,weight.x+weight.y)*smoothstep(.02,.3,(left+right)/scale);
    }
    rgb=c*(1.-.53*occlusion/12.);
}
