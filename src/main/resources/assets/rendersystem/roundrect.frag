#version 120

varying vec2 texCoord;
varying vec2 posCoord;

uniform vec2 position;
uniform vec2 size;
uniform float radius;
uniform vec4 cornerRadius;
uniform vec2 resolution;
uniform vec2 color_rg;
uniform vec2 color_ba;
uniform int outline;
uniform float lineWidth;

// 圆角矩形有符号距离场
float roundedBoxSDF(vec2 p, vec2 halfSize, vec4 cr, float fallback) {
    float r;
    if (p.x < 0.0 && p.y < 0.0) {
        r = cr.x;
    } else if (p.x >= 0.0 && p.y < 0.0) {
        r = cr.y;
    } else if (p.x < 0.0 && p.y >= 0.0) {
        r = cr.z;
    } else {
        r = cr.w;
    }
    if (r <= 0.0) {
        r = fallback;
    }
    vec2 q = abs(p) - halfSize + vec2(r);
    return min(max(q.x, q.y), 0.0) + length(max(q, vec2(0.0))) - r;
}

void main() {
    vec2 halfSize = size * 0.5;
    vec2 p = posCoord - halfSize;
    float d = roundedBoxSDF(p, halfSize, cornerRadius, radius);

    float aa = 1.0;
    float alpha = 1.0 - smoothstep(-aa, aa, d);

    if (outline == 1) {
        float inner = 1.0 - smoothstep(-aa, aa, d + lineWidth);
        alpha = alpha - inner;
    }

    if (alpha <= 0.001) {
        discard;
    }

    // color_rg = (r, g), color_ba = (b, a)
    vec3 rgb = vec3(color_rg.x, color_rg.y, color_ba.x);
    float a = color_ba.y;
    gl_FragColor = vec4(rgb, a * alpha);
}