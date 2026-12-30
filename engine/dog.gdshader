shader_type canvas_item;
render_mode unshaded;
uniform bool animated = false;
uniform float clock = 0.0;
uniform bool night = false;
void fragment() {
	vec4 base=texture(TEXTURE,UV);
	if (animated && base.a>0.0) {
		vec2 p=floor(UV*vec2(136.0,91.0));
		// Subtle light on the chest and back; paws, face, tail and silhouette
		// remain completely fixed instead of stretching the entire dog.
		float chest=pow(max(0.0,1.0-length((p-vec2(48.0,56.0))/vec2(17.0,14.0))),2.0);
		float back=pow(max(0.0,1.0-length((p-vec2(79.0,47.0))/vec2(20.0,12.0))),2.0);
		float breath=0.5+0.5*sin(clock*(night?0.95:1.45));
		base.rgb*=1.0+(chest+back*0.5)*breath*0.055;
	}
	COLOR=base;
}
