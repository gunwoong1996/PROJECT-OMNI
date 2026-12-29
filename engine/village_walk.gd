extends RefCounted
## Movement is constrained to the same authored paths as the existing village.
var nodes: Dictionary
var links: Dictionary = {}
var graph: AStar2D
var ids: Dictionary = {}
var names: Dictionary = {}
var at: String
var target = ""
var offset = 0.0
var route: Array = []
var automatic = false
var facing = "down"
var walked = 0.0
var moving = false

func _init(points: Dictionary, lanes: Array, start: String) -> void:
	nodes = points
	graph = AStar2D.new()
	for key in points:
		var id = ids.size()
		ids[key] = id
		names[id] = key
		links[key] = []
		graph.add_point(id, points[key])
	for lane in lanes:
		for i in range(lane.size()-1):
			var a: String = lane[i]
			var b: String = lane[i+1]
			if not links[a].has(b):
				links[a].append(b)
				links[b].append(a)
				graph.connect_points(ids[a],ids[b])
	at = start if nodes.has(start) else "home"

func pos() -> Vector2:
	var point: Vector2 = nodes[at]
	return point if target.is_empty() else point.move_toward(nodes[target],offset)

func nearest(point: Vector2, choices: Array = []) -> String:
	var found = ""
	var best = INF
	for key in (nodes.keys() if choices.is_empty() else choices):
		var distance: float = point.distance_to(nodes[key])
		if distance < best:
			best = distance
			found = key
	return found

func cancel() -> void:
	route.clear()
	automatic = false
	moving = false

func reverse() -> void:
	if not target.is_empty():
		offset = nodes[at].distance_to(nodes[target])-offset
		var previous = at
		at = target
		target = previous

func path_to(from: String, goal: String) -> Array:
	var result: Array = []
	var path = graph.get_id_path(ids[from],ids[goal])
	for i in range(1,path.size()):
		result.append(names[path[i]])
	return result

func route_length(from: String, path: Array) -> float:
	var cost = 0.0
	var prev = from
	for point in path:
		cost += nodes[prev].distance_to(nodes[point])
		prev = point
	return cost

func go(goal: String) -> bool:
	if not nodes.has(goal):
		return false
	if target.is_empty():
		route = path_to(at,goal)
	else:
		var back = path_to(at,goal)
		var onward = path_to(target,goal)
		if offset + route_length(at,back) < nodes[at].distance_to(nodes[target])-offset+route_length(target,onward):
			reverse()
			route = back
		else:
			route = onward
	automatic = not route.is_empty() or not target.is_empty()
	return automatic

func step(dt: float, direction := Vector2.ZERO, speed := 130.0) -> bool:
	moving = false
	if direction != Vector2.ZERO:
		cancel()
		direction = direction.normalized()
		if not target.is_empty() and (nodes[target]-nodes[at]).normalized().dot(direction)<-0.35:
			reverse()
	elif not automatic:
		return false
	var budget = clampf(dt,0.0,0.12)*speed
	while budget > 0.0001:
		if target.is_empty():
			if direction != Vector2.ZERO:
				var best = 0.3
				for n in links[at]:
					var score: float = (nodes[n]-nodes[at]).normalized().dot(direction)
					if score > best:
						best = score
						target = n
				if target.is_empty():
					break
			elif not route.is_empty():
				target = route.pop_front()
			else:
				automatic = false
				break
		var line: Vector2 = nodes[target]-nodes[at]
		facing = ("right" if line.x>0 else "left") if absf(line.x)>=absf(line.y) else ("down" if line.y>0 else "up")
		var movement = minf(budget,line.length()-offset)
		offset += movement
		budget -= movement
		walked += movement
		moving = moving or movement>0
		if offset >= line.length()-0.001:
			at = target
			target = ""
			offset = 0.0
	return moving
