#version 120

varying vec2 texCoord;
varying vec2 posCoord;

uniform vec2 position;
uniform vec2 size;

void main() {
    gl_Position = ftransform();
    texCoord = gl_MultiTexCoord0.xy;
    // 顶点位置（屏幕坐标）用于圆角 SDF 计算
    posCoord = gl_Vertex.xy - position;
}