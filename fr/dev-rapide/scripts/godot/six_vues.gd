extends Node
## La même scène vue de six endroits à la fois : elle ne se joue qu'une fois, six caméras la filment. Un défaut caché dans une vue
## (un corps qui en traverse un autre, une toupie, des pieds qui glissent) se voit dans une autre, à la même seconde.
##   var v = load("res://six_vues.gd").new(); add_child(v); v.pose(camera)          camera : celle du joueur ou de la scène
##   v.cible = noeud ou point        ce qu'on regarde ; sinon, le plus proche devant la caméra parmi les noeuds du groupe « vues »
## Outil de contrôle : jamais dans le jeu livré. La taille des vues suit celle de la fenêtre (1920 x 1080 : six vues de 640 x 540).
const NOMS := ["SES YEUX", "PAR-DERRIÈRE", "DE FACE", "DE PROFIL", "DU DESSUS", "LES PIEDS"]
const FOV := [0.0, 60.0, 42.0, 42.0, 50.0, 38.0]
var source: Camera3D
var cible: Variant = null
var _vues: Array = []
var _cams: Array = []
var _heure: Label
var _t := 0.0
var _point := Vector3.INF        # ce que regardent les vues, sans à-coup
var _axe := 0.0                  # d'où : tourne lentement, sinon les vues donnent le tournis
var _qui: Node3D
var _repere: MeshInstance3D      # là où il se tient, en bleu : visible partout sauf dans ses yeux


func pose(cam: Camera3D) -> void:
	source = cam
	process_priority = 1000      # après la caméra du film
	var toile := CanvasLayer.new()
	toile.layer = 127
	add_child(toile)
	var fond := ColorRect.new()
	fond.color = Color.BLACK
	fond.set_anchors_preset(Control.PRESET_FULL_RECT)
	toile.add_child(fond)
	var taille := get_viewport().get_visible_rect().size
	var une := Vector2i(int(taille.x / 3.0), int(taille.y / 2.0))
	for k in 6:
		var v := SubViewport.new()
		v.size = une
		v.world_3d = get_viewport().find_world_3d()
		v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		v.audio_listener_enable_3d = false
		add_child(v)
		var c := Camera3D.new()
		c.near = 0.05
		c.far = cam.far
		c.attributes = cam.attributes
		c.environment = cam.environment
		if k > 0:
			c.fov = FOV[k]
		v.add_child(c)
		c.current = true
		_vues.append(v)
		_cams.append(c)
		var im := TextureRect.new()
		im.texture = v.get_texture()
		im.position = Vector2((k % 3) * une.x, (k / 3) * une.y)
		im.size = Vector2(une) - Vector2(2, 2)
		toile.add_child(im)
		_mot(toile, NOMS[k], im.position + Vector2(10, 6))
	_heure = _mot(toile, "", Vector2(une.x - 110, 6))
	_repere = MeshInstance3D.new()
	var forme := CapsuleMesh.new()
	forme.radius = 0.22
	forme.height = 1.72
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.2, 0.55, 1.0, 0.35)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_PIXEL_ALPHA      # tout contre une caméra, le repère s'efface
	mat.distance_fade_min_distance = 0.7
	mat.distance_fade_max_distance = 1.8
	forme.material = mat
	_repere.mesh = forme
	_repere.layers = 1 << 19
	_repere.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_repere)
	(_cams[0] as Camera3D).cull_mask &= ~(1 << 19)
	source.cull_mask &= ~(1 << 19)


func _mot(toile: CanvasLayer, texte: String, ou: Vector2) -> Label:
	var l := Label.new()
	l.text = texte
	l.position = ou
	l.add_theme_font_size_override("font_size", 20)
	l.add_theme_constant_override("outline_size", 8)
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	toile.add_child(l)
	return l


## Le corps qu'il regarde : le plus proche de l'axe de ses yeux, à moins de 9 m. On garde le même tant qu'il reste dans le champ.
func _choisir(e: Transform3D) -> Vector3:
	if cible is Vector3:
		return cible
	if cible is Node3D and is_instance_valid(cible):
		return _coeur(cible)
	var av := -e.basis.z
	var note := 0.55
	var qui: Node3D = null
	for n: Node in get_tree().get_nodes_in_group("vues"):
		var d := _coeur(n) - e.origin
		var l := d.length()
		if l > 9.0 or l < 0.1:
			continue
		var x := av.dot(d / l) - l * 0.05 + (0.25 if n == _qui else 0.0)
		if x > note and (n == _qui or _se_voit(e.origin, _coeur(n))):
			note = x
			qui = n
	if qui == null or qui != _qui or _t - _vu_t > 0.5:      # derrière une porte fermée, il ne compte plus
		_vu_t = _t
		if qui != null and not _se_voit(e.origin, _coeur(qui)):
			qui = null
	_qui = qui
	return _coeur(qui) if qui != null else e.origin - Vector3(0, 0.6, 0)      # personne : on se regarde, lui


var _vu_t := 0.0
func _se_voit(de: Vector3, vers: Vector3) -> bool:
	return _place_libre(de, vers).distance_to(vers) < 0.25


## Le milieu du corps. Origine aux pieds : un mètre plus haut. À adapter si vos personnages ont leur origine ailleurs.
func _coeur(n: Variant) -> Vector3:
	return (n as Node3D).global_position + Vector3.UP


## Une vue ne se met pas dans un mur : elle s'arrête 12 cm avant.
func _place_libre(de: Vector3, vers: Vector3) -> Vector3:
	var q := PhysicsRayQueryParameters3D.create(de, vers, 1)
	var h := source.get_world_3d().direct_space_state.intersect_ray(q)
	for k in 6:
		if h.is_empty() or not h.collider is RigidBody3D:
			break
		q.exclude = q.exclude + [h.rid]      # les corps ne sont pas des murs
		h = source.get_world_3d().direct_space_state.intersect_ray(q)
	if h.is_empty():
		return vers
	return (h.position as Vector3) - (vers - de).normalized() * 0.12


func _process(dt: float) -> void:
	if not is_instance_valid(source):
		return
	_t += dt
	_heure.text = "%.1f s" % _t
	var e := source.global_transform
	(_cams[0] as Camera3D).global_transform = e
	(_cams[0] as Camera3D).fov = source.fov
	_repere.global_position = e.origin - Vector3(0, 0.78, 0)
	var p := _choisir(e)
	_point = p if _point == Vector3.INF or _point.distance_to(p) > 6.0 else _point.lerp(p, 1.0 - exp(-dt * 5.0))
	var d := _point - e.origin
	var cap := atan2(d.x, d.z) if Vector2(d.x, d.z).length() > 0.3 else atan2(-e.basis.z.x, -e.basis.z.z)
	_axe = cap if _t < 0.1 else lerp_angle(_axe, cap, 1.0 - exp(-dt * 1.5))
	var av := Vector3(sin(_axe), 0, cos(_axe))
	var cote := Vector3(av.z, 0, -av.x)
	_vise(1, e.origin - Vector3(0, 0.1, 0), e.origin - av * 2.6 + Vector3(0, 0.9, 0) + cote * 0.7, _point)
	_vise(2, _point, _point + av * 3.4 + Vector3(0, 0.35, 0), _point - Vector3(0, 0.1, 0))
	_vise(3, _point, _point + cote * 3.4 + Vector3(0, 0.35, 0), _point - Vector3(0, 0.1, 0))
	_vise(4, _point, _point + Vector3(0, 4.6, 0) - av * 0.02, _point)
	_vise(5, _point - Vector3(0, 0.6, 0), _point + cote * -2.3 + av * 1.0 - Vector3(0, 0.75, 0), _point - Vector3(0, 0.95, 0))


func _vise(k: int, de: Vector3, ou: Vector3, quoi: Vector3) -> void:
	var c := _cams[k] as Camera3D
	c.global_position = _place_libre(de, ou)
	var x := quoi - c.global_position
	if x.length() > 0.05:
		c.look_at(quoi, Vector3(sin(_axe), 0, cos(_axe)) if absf(x.normalized().y) > 0.98 else Vector3.UP)
