#version 120

varying vec2 texCoord;
varying vec2 oneTexel;

uniform sampler2D shapes;
uniform sampler2D tex;
uniform vec2 resolution;

void main() {
    vec4 shape = texture2D(shapes, texCoord);
    vec4 blurred = texture2D(tex, texCoord);
    gl_FragColor = vec4(blurred.rgb, blurred.a * shape.a);
}
