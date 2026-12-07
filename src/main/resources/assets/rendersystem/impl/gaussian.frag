#version 120

varying vec2 texCoord;
varying vec2 oneTexel;

uniform sampler2D tex;
uniform sampler2D mask;
uniform vec2 direction;
uniform vec2 resolution;
uniform float power;
uniform int isFirstPass;

// 9-tap gaussian weights
const float weights[5] = float[](0.227027, 0.1945946, 0.1216216, 0.054054, 0.016216);

void main() {
    vec2 texelStep = direction * oneTexel * power;
    vec4 sum = texture2D(tex, texCoord) * weights[0];
    for (int i = 1; i < 5; i++) {
        sum += texture2D(tex, texCoord + texelStep * float(i)) * weights[i];
        sum += texture2D(tex, texCoord - texelStep * float(i)) * weights[i];
    }
    float maskAlpha = texture2D(mask, texCoord).a;
    gl_FragColor = vec4(sum.rgb, sum.a * maskAlpha);
}