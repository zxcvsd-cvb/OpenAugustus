#version 120

varying vec2 texCoord;
varying vec2 oneTexel;

uniform sampler2D tex;
uniform vec2 resolution;
uniform float offset;

void main() {
    vec2 texelStep = oneTexel * (offset + 0.5);
    vec4 sum = vec4(0.0);
    sum += texture2D(tex, texCoord + vec2(-texelStep.x * 2.0, 0.0));
    sum += texture2D(tex, texCoord + vec2(-texelStep.x, texelStep.y));
    sum += texture2D(tex, texCoord + vec2(0.0, texelStep.y * 2.0));
    sum += texture2D(tex, texCoord + vec2(texelStep.x, texelStep.y));
    sum += texture2D(tex, texCoord + vec2(texelStep.x * 2.0, 0.0));
    sum += texture2D(tex, texCoord + vec2(texelStep.x, -texelStep.y));
    sum += texture2D(tex, texCoord + vec2(0.0, -texelStep.y * 2.0));
    sum += texture2D(tex, texCoord + vec2(-texelStep.x, -texelStep.y));
    gl_FragColor = sum * 0.125;
}