shader_type canvas_item;
render_mode unshaded;
uniform sampler2D cloud_background : filter_nearest;
uniform sampler2D cloud_mask : filter_nearest;
uniform sampler2D weather_mask : filter_nearest;
uniform sampler2D detail_mask : filter_nearest;
uniform sampler2D cloud_a : filter_nearest;
uniform sampler2D cloud_b : filter_nearest;
uniform bool animated = false;
uniform bool night = false;
uniform int weather = 0; // 0 clear/unknown, 1 rain, 2 snow, 3 fog, 4 overcast
uniform float daylight = 0.5;
uniform float clock = 0.0;

float random_cell(vec2 p) {
	return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);
}
vec4 cloud_at(sampler2D sprite,vec2 p,float pos,float lane,vec2 extent) {
	vec2 uv=(p-vec2(floor(pos),floor(lane)))/extent;
	if (uv.x<0.0 || uv.x>=1.0 || uv.y<0.0 || uv.y>=1.0) {return vec4(0.0);}
	return texture(sprite,uv);
}
void fragment() {
	vec2 p=floor(UV*vec2(768.0,512.0));
	vec4 base=texture(TEXTURE,UV);
	if (animated) {
		// Never displace room UVs. Head, neck, clothing and furniture retain
		// every original pixel; all motion is confined to separate overlays.
		float cloud=texture(cloud_mask,UV).r;
		float glass=texture(weather_mask,UV).r;
		vec3 details=texture(detail_mask,UV).rgb;
		if (cloud>0.1) {
			base=texture(cloud_background,UV);
			vec4 a=cloud_at(cloud_a,p,155.0+mod(106.0+clock*12.0,460.0),night?102.0:89.0,night?vec2(78.0,21.0):vec2(94.0,33.0));
			vec4 b=cloud_at(cloud_b,p,155.0+mod(231.0+clock*19.0,460.0),night?108.0:105.0,night?vec2(85.0,23.0):vec2(104.0,35.0));
			vec4 c=cloud_at(cloud_a,p,155.0+mod(8.0+clock*7.5,460.0),night?99.0:77.0,night?vec2(63.0,17.0):vec2(70.0,27.0));
			base.rgb=mix(base.rgb,c.rgb,c.a*cloud*0.55);
			base.rgb=mix(base.rgb,a.rgb,a.a*cloud*0.84);
			base.rgb=mix(base.rgb,b.rgb,b.a*cloud*0.92);
		}
		if (glass>0.5) {
			// Light follows the existing Seoul solar calculation; no additional network request.
			base.rgb*=mix(0.94,1.045,daylight);
			if (weather==3 || weather==4) {
				float haze=(weather==3?0.25:0.13)*(0.85+0.15*sin(clock*0.12+p.y*0.018));
				base.rgb=mix(base.rgb,night?vec3(0.32,0.37,0.48):vec3(0.72,0.76,0.79),haze);
			}
			if (weather==1 || weather==2) {
				// Two depth layers, independent speed and slanted rain / drifting snow.
				for (int i=0;i<2;i++) {
					float layer=float(i);
					float speed=weather==1?95.0+layer*52.0:12.0+layer*11.0;
					vec2 spacing=vec2(19.0-layer*4.0,31.0-layer*6.0);
					vec2 q=p-vec2(weather==1?-clock*(15.0+layer*5.0):sin(clock*0.75+p.y*0.035+layer*1.9)*3.0,clock*speed);
					vec2 cell=floor(q/spacing);
					vec2 f=mod(q,spacing);
					float seed=random_cell(cell+vec2(layer*67.0,layer*31.0));
					float xx=seed*(spacing.x-3.0)-(weather==1?f.y*0.18:0.0);
					if (seed>0.57 && abs(f.x-xx)<(weather==1?0.75:1.0+layer*0.5) && f.y<(weather==1?5.0+layer*4.0:1.4+layer)) {
						base.rgb=mix(base.rgb,vec3(0.82,0.91,0.98),(night?0.26:0.43)*(0.65+layer*0.35));
					}
				}
			} else if (night && weather==0 && p.y<100.0) {
				float r=random_cell(floor(p/vec2(3.0)));
				if (r>0.994 && mod(p.x,3.0)<1.0 && mod(p.y,3.0)<1.0) {
					base.rgb=mix(base.rgb,vec3(0.94,0.91,0.79),0.34*pow(0.5+0.5*sin(clock*1.15+r*100.0),3.0));
				}
			}
		}
		// Lighting only; never sample displaced pixels of the character.
		float lamp=pow(max(0.0,1.0-length((p-vec2(486.0,244.0))/vec2(48.0,56.0))),2.0);
		float glow=0.5+0.34*sin(clock*0.85)+0.16*sin(clock*1.9);
		base.rgb*=1.0+lamp*(night?0.10:0.045)*glow;
		// Warm light gently travels over the book and leaves, without warping them.
		float page_glint=pow(max(0.0,1.0-abs(p.x-(404.0+mod(clock*7.0,56.0)))/7.0),2.0);
		base.rgb+=vec3(0.045,0.030,0.012)*details.r*page_glint;
		base.rgb*=1.0+details.g*0.028*sin(clock*0.65+p.x*0.08);
		// Sparse, slow dust motes only in the lamp's light cone.
		if (details.b>0.1) {
			vec2 q=p-vec2(sin(clock*0.42+p.y*0.03)*3.0,-clock*3.0);
			vec2 cell=floor(q/vec2(21.0,23.0));
			vec2 f=mod(q,vec2(21.0,23.0));
			float seed=random_cell(cell);
			if(seed>0.78 && abs(f.x-seed*18.0)<0.8 && abs(f.y-seed*19.0)<0.8) {
				base.rgb=mix(base.rgb,vec3(1.0,0.87,0.61),details.b*0.23);
			}
		}
	}
	COLOR=base;
}
