#version 120

varying vec2 texCoord;
varying vec2 oneTexel;

uniform sampler2D tex;
uniform sampler2D mask;
uniform vec2 direction;
uniform vec2 resolution;
uniform float power;
uniform int isFirstPass;

void main() {
    vec2 texelStep = direction * oneTexel * power;
    vec4 sum = vec4(0.0);
    sum += texture2D(tex, texCoord - texelStep * 4.0) * 0.051;
    sum += texture2D(tex, texCoord - texelStep * 3.0) * 0.0918;
    sum += texture2D(tex, texCoord - texelStep * 2.0) * 0.12245;
    sum += texture2D(tex, texCoord - texelStep * 1.0) * 0.1531;
    sum += texture2D(tex, texCoord) * 0.1633;
    sum += texture2D(tex, texCoord + texelStep * 1.0) * 0.1531;
    sum += texture2D(tex, texCoord + texelStep * 2.0) * 0.12245;
    sum += texture2D(tex, texCoord + texelStep * 3.0) * 0.0918;
    sum += texture2D(tex, texCoord + texelStep * 4.0) * 0.051;
    float maskAlpha = texture2D(mask, texCoord).a;
    gl_FragColor = vec4(sum.rgb, sum.a * maskAlpha);
}