extends SceneTree
# Combien coûte la physique seule, sans aucun script de jeu ? L'écart avec le vrai jeu est à vos scripts.
#   godot --headless --fixed-fps 60 --path <projet> -s /chemin/banc_jolt.gd -- [corps=30] [pieces=24] [pas=300]
# Le projet doit nommer son moteur physique : un project.godot écrit à la main sans ce réglage n'utilise PAS Jolt.
#   [physics]
#   3d/physics_engine="Jolt Physics"
# Chaque corps est une chaîne de boîtes tenues par des articulations. Sol plat ; les corps ne se touchent pas entre eux.
# « pas » : le calcul de la physique. « retour » : les positions rendues aux nœuds, et le reste du tour de boucle.
# Médiane puis 99 %, en millisecondes. --fixed-fps 60 : un pas de physique par image, sans attendre l'horloge.
# C'est un plancher : ni murs, ni contacts entre corps, ni scripts. Deux passages au moins ; à 10 ou 20 % près si la machine travaille.

class Borne extends Node: # passe en dernier dans _physics_process : juste après commence le pas de physique
	var t := 0
	func _physics_process(_d: float) -> void: t = Time.get_ticks_usec()

var borne := Borne.new()
var monde: Node3D
var pieces: Array[RigidBody3D] = []

func option(nom: String, defaut: int) -> int:
	for a in OS.get_cmdline_user_args():
		if a.begins_with(nom + "="): return int(a.get_slice("=", 1))
	return defaut

func q(l: PackedFloat64Array, x: float) -> float:
	l.sort()
	return l[mini(l.size() - 1, int(l.size() * x))]

func peuple(corps: int, n: int) -> void:
	if monde: monde.free()
	monde = Node3D.new(); pieces.clear(); root.add_child(monde)
	var sol := StaticBody3D.new(); var fs := CollisionShape3D.new(); var bs := BoxShape3D.new()
	bs.size = Vector3(400, 1, 400); fs.shape = bs; sol.position.y = -0.5; sol.add_child(fs); monde.add_child(sol)
	var forme := BoxShape3D.new(); forme.size = Vector3(0.12, 0.12, 0.12)
	for c in corps:
		var avant: RigidBody3D
		for i in n:
			var r := RigidBody3D.new(); var f := CollisionShape3D.new()
			f.shape = forme; r.add_child(f); r.can_sleep = false; r.collision_layer = 2; r.collision_mask = 1
			r.position = Vector3(c % 10 * 5.0 + i * 0.15, 0.6, c / 10 * 3.0); monde.add_child(r); pieces.append(r)
			if avant:
				var j := Generic6DOFJoint3D.new(); j.position = r.position - Vector3(0.075, 0, 0); monde.add_child(j)
				j.node_a = j.get_path_to(avant); j.node_b = j.get_path_to(r)
			avant = r

func mesure(nom: String, n: int, action := Callable()) -> void:
	var pas := PackedFloat64Array(); var retour := PackedFloat64Array(); var fin := 0
	for i in n + 30:
		await physics_frame
		if fin and i > 30: retour.append((Time.get_ticks_usec() - fin) / 1000.0)
		if action.is_valid(): action.call(i)
		await process_frame
		fin = Time.get_ticks_usec()
		if i >= 30: pas.append((fin - borne.t) / 1000.0)
	var dort := 0
	for p in pieces: dort += 1 if p.sleeping else 0
	print("[physique] %-44s pas %6.2f / %6.2f   retour %5.2f ms   (%d endormies sur %d)" % [nom, q(pas, 0.5), q(pas, 0.99), q(retour, 0.5), dort, pieces.size()])

func bouge(i: int) -> void:
	for p in pieces: p.global_position.x += 0.01 if i % 2 else -0.01

func _initialize() -> void: tour()

func tour() -> void:
	borne.process_physics_priority = 1 << 20; root.add_child(borne)
	var c := option("corps", 30); var n := option("pieces", 24); var k := option("pas", 300)
	print("[physique] %s, %d fils" % [PhysicsServer3D.get_class() + " " + str(ProjectSettings.get_setting("physics/3d/physics_engine")), OS.get_processor_count()])
	if ProjectSettings.get_setting("physics/3d/physics_engine") != "Jolt Physics": print("[physique] ATTENTION : ce projet n'a pas choisi Jolt")
	peuple(0, n); await mesure("aucun corps", k)
	peuple(c, n); await mesure("%d corps de %d pièces, éveillés" % [c, n], k)
	for p in pieces: p.freeze_mode = RigidBody3D.FREEZE_MODE_KINEMATIC; p.freeze = true
	await mesure("les mêmes, figés, immobiles", k)
	await mesure("les mêmes, figés, déplacés à chaque pas", k, bouge)
	for p in pieces: p.freeze = false; p.can_sleep = true
	for i in 600: await physics_frame
	await mesure("les mêmes, droit de dormir, 10 s après", k)
	peuple(c * 2, n); await mesure("%d corps de %d pièces, éveillés" % [c * 2, n], k)
	n = maxi(1, n * 2 / 3); peuple(c, n); await mesure("%d corps de %d pièces, éveillés" % [c, n], k)
	print("FINI"); quit()
