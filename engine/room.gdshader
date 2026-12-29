shader_type canvas_item;
render_mode unshaded;
uniform sampler2D cloud_background : filter_nearest;
uniform sampler2D cloud_mask : filter_nearest;
uniform sampler2D weather_mask : filter_nearest;
uniform sampler2D cloud_a : filter_nearest;
uniform sampler2D cloud_b : filter_nearest;
uniform bool animated = false;
uniform bool night = false;
uniform int weather = 0;
uniform float clock = 0.0;

float random_cell(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

vec4 cloud_at(sampler2D sprite, vec2 p, float pos, float lane, vec2 extent) {
	vec2 uv = (p - vec2(pos,lane)) / extent;
	if (uv.x < 0.0 || uv.x >= 1.0 || uv.y < 0.0 || uv.y >= 1.0) { return vec4(0.0); }
	return texture(sprite, uv);
}

void fragment() {
	vec2 p = floor(UV * vec2(768.0,512.0));
	vec4 base = texture(TEXTURE, UV);
	if (animated) {
		// Local one-pixel breathing; fixed edges keep the original room intact.
		float body = 1.0 - smoothstep(0.0,1.0,length((p-vec2(368.0,265.0))/vec2(43.0,56.0)));
		vec2 sample_uv = (p + vec2(0.0,round(sin(clock*1.8)*1.5*body)) + vec2(0.5))/vec2(768.0,512.0);
		base = texture(cloud_background, sample_uv);
		float mask = texture(cloud_mask, UV).r;
		if (mask > 0.1) {
			vec2 size = night ? vec2(75.0,20.0) : vec2(94.0,34.0);
			vec4 a = cloud_at(cloud_a,p,184.0+mod(104.0+clock*22.0,450.0),night?104.0:91.0,size);
			vec4 b = cloud_at(cloud_b,p,184.0+mod(232.0+clock*30.0,450.0),night?107.0:105.0,size);
			vec4 c = cloud_at(cloud_a,p,184.0+mod(6.0+clock*16.0,450.0),night?110.0:82.0,size);
			base.rgb = mix(base.rgb,a.rgb,a.a*mask);
			base.rgb = mix(base.rgb,b.rgb,b.a*mask);
			base.rgb = mix(base.rgb,c.rgb,c.a*mask);
		}
		float lamp = pow(max(0.0,1.0-length((p-vec2(486.0,244.0))/vec2(48.0,56.0))),2.0);
		base.rgb *= 1.0 + lamp * (night?0.19:0.09) * (0.45+0.55*sin(clock*2.2));
		if (weather != 0 && texture(weather_mask,UV).r > 0.5) {
			vec2 q = p - vec2(0.0,clock*(weather==1?110.0:18.0));
			vec2 cell = floor(q/vec2(15.0,24.0));
			vec2 f = mod(q,vec2(15.0,24.0));
			float seed = random_cell(cell);
			if (seed > 0.53 && abs(f.x-seed*12.0)<1.0 && f.y < (weather==1?6.0:2.0)) {
				base.rgb = mix(base.rgb,vec3(0.82,0.91,0.98),night?0.38:0.60);
			}
		} else if (night && p.y < 126.0 && texture(weather_mask, UV).r > 0.5) {
			// Only tiny sky highlights; original stars and moon remain.
			float r = random_cell(floor(p/vec2(3.0)));
			if (r > 0.994 && mod(p.x,3.0)<1.0 && mod(p.y,3.0)<1.0) {
				base.rgb = mix(base.rgb,vec3(0.94,0.91,0.79),0.45*pow(0.5+0.5*sin(clock*1.6+r*100.0),3.0));
			}
		}
	}
	COLOR = base;
}
