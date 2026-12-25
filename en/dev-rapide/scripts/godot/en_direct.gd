extends Node
## Le jeu change pendant qu'on y joue (idée du joueur). Éteint sauf avec l'option --en-direct=<dossier>.
##   Le portable reçoit du PC IA <dossier>/neuf/<fichiers>, puis <dossier>/envoi.json : {num, nom, fichiers, regles}.
##   Ici : sauvegarde, copie des anciens fichiers, pose des neufs, rechargement. Un seul script refusé et tout revient.
##   regles : [["res://script.gd", "variable static", valeur], ["/root/chemin", "propriété", valeur]]
##   Une petite boîte en haut à gauche dit ce qui se passe, comme le journal d'un serveur ; journal.txt y ajoute les mots des Claude
##   (« en cours : … »). F12 : le jeu se met en pause et on écrit au Claude ; Entrée envoie, Échap referme. La demande part dans
##   demandes.jsonl avec une photo de la vue (vues/<n>.jpg), l'endroit et ce qu'on vise. Maj+F12 revient au changement d'avant. <dossier>/etat.json dit chaque seconde où l'on est et la fluidité.
## Un script peut avoir « func a_chaud() » : elle est appelée sur ses objets après le rechargement, pour refaire ce qui doit l'être.

var ou := ""
var num := 0
var _pile: Array = []            # changements posés : {nom, avant: {chemin: texte ou null}, regles: [[qui, quoi, ancienne valeur]]}
var _t := 0.0
var _te := 0.0
var _pire := 0.0
const LIGNES := 7
const COULEURS := {"fait": "9fe08a", "refus": "ff8a70", "cours": "ffd27a", "retour": "9cc8ff", "mot": "e8e4da", "toi": "ffffff"}
var _boite: PanelContainer
var _mot: RichTextLabel
var _journal: Array[String] = []
var _gardee := false              # ouverte pour écrire
var _saisie: LineEdit
var _liste: ScrollContainer       # carte d'essai : ce qu'il y a à essayer (un nœud du groupe « essais » avec essais() et va(i))
var _avis := {}                   # nom de l'essai -> "bon" | "à revoir"
var _pause_avant := false
var _souris_avant := Input.MOUSE_MODE_CAPTURED
var _demandes := 0
var _photo: Image
var _vu := {}
var _lu := 0                      # lignes de journal.txt déjà montrées
var _reste := 0.0


static func pour(n: Node) -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--en-direct=") and not n.get_tree().root.has_node("EnDirect"):
			var d: Node = new()
			d.name = "EnDirect"
			d.set("ou", a.trim_prefix("--en-direct=").trim_suffix("/"))
			n.get_tree().root.add_child.call_deferred(d)


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var c := CanvasLayer.new()
	c.layer = 120
	add_child(c)
	_boite = PanelContainer.new()
	var fond := StyleBoxFlat.new()
	fond.bg_color = Color(0.03, 0.035, 0.04, 0.72)
	fond.set_content_margin_all(9.0)
	fond.border_width_left = 3
	fond.border_color = Color(0.72, 0.09, 0.09)
	_boite.add_theme_stylebox_override("panel", fond)
	_boite.position = Vector2(18, 52)
	_boite.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_mot = RichTextLabel.new()
	_mot.bbcode_enabled = true
	_mot.fit_content = true
	_mot.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_mot.custom_minimum_size = Vector2(380, 0)
	_mot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_mot.add_theme_font_size_override("normal_font_size", 14)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 8)
	_boite.add_child(col)
	col.add_child(_mot)
	_saisie = LineEdit.new()
	_saisie.placeholder_text = "Dis ce qu'il faut changer, puis Entrée"
	_saisie.max_length = 600
	_saisie.visible = false
	_saisie.text_submitted.connect(_demande)
	col.add_child(_saisie)
	_liste = ScrollContainer.new()
	_liste.custom_minimum_size = Vector2(560, 430)
	_liste.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_liste.visible = false
	col.add_child(_liste)
	if FileAccess.file_exists(ou + "/demandes.jsonl"):
		_demandes = FileAccess.get_file_as_string(ou + "/demandes.jsonl").strip_edges().split("\n", false).size()
	_boite.visible = false
	c.add_child(_boite)
	_lu = _journal_dehors().size()
	var e := _lis()
	num = int(e.get("num", 0))      # ce qui était déjà là au lancement est déjà dans les fichiers
	_etat("prêt")


func _process(dt: float) -> void:
	_t += dt
	_te += dt
	_pire = maxf(_pire, dt)
	if _reste > 0.0:
		_reste -= dt
		_boite.visible = _gardee or _reste > 0.0
	if _te >= 1.0:
		_etat("joue")
		_te = 0.0
		_pire = 0.0
	if _t < 0.4:
		return
	_t = 0.0
	var L := _journal_dehors()
	for i in range(_lu, L.size()):
		_dit(L[i], "cours" if L[i].begins_with("en cours") else "mot")
	_lu = L.size()
	var e := _lis()
	if int(e.get("num", 0)) > num:
		num = int(e.num)
		pose(e)


func _input(e: InputEvent) -> void:
	var k := e as InputEventKey
	if k == null or not k.pressed or k.echo:
		return
	if k.physical_keycode == KEY_F12:
		if k.shift_pressed:
			defait()
		elif _gardee:
			_ferme()
		else:
			_ouvre()
		get_viewport().set_input_as_handled()
	elif _gardee and k.physical_keycode == KEY_ESCAPE:
		_ferme()
		get_viewport().set_input_as_handled()


func _ouvre() -> void:
	_vu = _regarde()
	_photo = null
	if DisplayServer.get_name() != "headless":
		_boite.visible = false      # la photo montre le jeu, pas la boîte
		await RenderingServer.frame_post_draw
		_photo = get_viewport().get_texture().get_image()
	_gardee = true
	_pause_avant = get_tree().paused
	_souris_avant = Input.mouse_mode
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_saisie.visible = true
	_dresse()
	_montre()
	_saisie.grab_focus()


func _ferme() -> void:
	_gardee = false
	_saisie.release_focus()
	_liste.visible = false
	_saisie.visible = false
	get_tree().paused = _pause_avant
	Input.mouse_mode = _souris_avant
	_reste = 6.0
	_montre()


## Un essai par ligne : y aller, puis « Bon » ou « À revoir ». L'avis part à Claude comme une demande.
func _dresse() -> void:
	for n in _liste.get_children():
		_liste.remove_child(n)
		n.queue_free()
	var carte := get_tree().get_first_node_in_group("essais")
	_liste.visible = carte != null
	if carte == null:
		return
	var v := VBoxContainer.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_liste.add_child(v)
	var L: Array = carte.call("essais")
	for i in L.size():
		var nom := str(L[i][0]).strip_edges()
		var h := HBoxContainer.new()
		v.add_child(h)
		var b := Button.new()
		b.text = nom
		b.tooltip_text = str(L[i][1])
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.custom_minimum_size = Vector2(200, 0)
		b.pressed.connect(func() -> void:
			_ferme()
			carte.call("va", i)
			_dit("%s : %s" % [nom, L[i][1]]))
		h.add_child(b)
		var q := Label.new()
		q.text = str(L[i][1])
		q.add_theme_font_size_override("font_size", 12)
		q.modulate.a = 0.75
		q.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		q.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		h.add_child(q)
		for avis: String in ["Bon", "À revoir"]:
			var a := Button.new()
			a.text = avis
			a.toggle_mode = true
			a.button_pressed = str(_avis.get(nom, "")) == avis
			a.pressed.connect(func() -> void:
				_avis[nom] = avis
				if avis == "Bon":
					_demande(nom + " : bon")
				else:
					_saisie.text = nom + " : "
					_saisie.grab_focus()
					_saisie.caret_column = _saisie.text.length())
			h.add_child(a)


func _demande(t: String) -> void:
	t = t.strip_edges()
	_saisie.text = ""
	if t != "":
		_demandes += 1
		var d := {"n": _demandes, "heure": Time.get_time_string_from_system(), "texte": t, "images_par_s": Engine.get_frames_per_second(), "change": num}
		d.merge(_vu)
		if _photo != null:
			DirAccess.make_dir_recursive_absolute(ou + "/vues")
			_photo.save_jpg(ou + "/vues/%d.jpg" % _demandes, 0.85)
			d["photo"] = "vues/%d.jpg" % _demandes
		var ch := ou + "/demandes.jsonl"
		var f := FileAccess.open(ch, FileAccess.READ_WRITE if FileAccess.file_exists(ch) else FileAccess.WRITE)
		if f == null:
			_dit("demande perdue : je n'arrive pas à l'écrire", "refus")
		else:
			f.seek_end()
			f.store_line(JSON.stringify(d))
			f.close()
			_dit("toi : " + t, "toi")
	_ferme()


## Ce que la caméra vise : l'endroit, la chose au centre, le corps le plus proche du regard.
func _regarde() -> Dictionary:
	var c := get_viewport().get_camera_3d()
	if c == null:
		return {}
	var o := c.global_position
	var av := -c.global_basis.z
	var d := {"ici": [snappedf(o.x, 0.01), snappedf(o.y, 0.01), snappedf(o.z, 0.01)], "vers": [snappedf(av.x, 0.001), snappedf(av.y, 0.001), snappedf(av.z, 0.001)]}
	var q := PhysicsRayQueryParameters3D.create(o + av * 0.4, o + av * 80.0)
	var h := c.get_world_3d().direct_space_state.intersect_ray(q)
	if not h.is_empty():
		var n := h.collider as Node
		d["vise"] = str(n.get_path()) if n != null else ""
		d["vise_a"] = snappedf(o.distance_to(h.position), 0.01)
		var m := n
		while m != null and m.get_script() == null:
			m = m.get_parent()
		if m != null:
			d["script"] = (m.get_script() as Script).resource_path
	return d


func _journal_dehors() -> PackedStringArray:
	return FileAccess.get_file_as_string(ou + "/journal.txt").strip_edges().split("\n", false) if FileAccess.file_exists(ou + "/journal.txt") else PackedStringArray()


func _lis() -> Dictionary:
	var t := FileAccess.get_file_as_string(ou + "/envoi.json") if FileAccess.file_exists(ou + "/envoi.json") else ""
	var d: Variant = JSON.parse_string(t) if t != "" else null
	return d if d is Dictionary else {}


func pose(e: Dictionary) -> bool:
	var nom := str(e.get("nom", "changement"))
	var avant := {}
	var neufs := {}
	for f: String in e.get("fichiers", []):
		if f.contains("..") or f.begins_with("/"):
			return _rate(nom, "chemin refusé : " + f)
		if not FileAccess.file_exists(ou + "/neuf/" + f):
			return _rate(nom, "fichier absent : " + f)
		neufs[f] = FileAccess.get_file_as_string(ou + "/neuf/" + f)
		avant[f] = FileAccess.get_file_as_string("res://" + f) if FileAccess.file_exists("res://" + f) else null
	var sa := get_tree().root.find_child("SauvesAuto", true, false)
	if sa != null:
		sa.call("garder")
	var t0 := Time.get_ticks_usec()
	var faute := _recharge(neufs)
	if faute != "":
		_recharge(avant)
		return _rate(nom, faute)
	var regles := []
	for r: Array in e.get("regles", []):
		var qui: Object = load(r[0]) if str(r[0]).begins_with("res://") else get_node_or_null(NodePath(str(r[0])))
		if qui == null or qui.get(r[1]) == null:
			_recharge(avant)
			_remet(regles)
			return _rate(nom, "réglage inconnu : %s %s" % [r[0], r[1]])
		regles.append([qui, r[1], qui.get(r[1])])
		qui.set(r[1], r[2])
	_pile.append({"nom": nom, "avant": avant, "regles": regles})
	_dit("changé : " + nom, "fait")
	_etat("posé", {"nom": nom, "ms": (Time.get_ticks_usec() - t0) / 1000.0})
	return true


func defait() -> void:
	if _pile.is_empty():
		_dit("Rien à défaire")
		return
	var d: Dictionary = _pile.pop_back()
	_remet(d.regles)
	_recharge(d.avant)
	_dit("comme avant : " + str(d.nom), "retour")
	_etat("défait", {"nom": d.nom})


func _remet(L: Array) -> void:
	for r: Array in L:
		if is_instance_valid(r[0]):
			(r[0] as Object).set(r[1], r[2])


## Écrit et recharge ; rend la première faute, "" si tout est bon. Un texte null : le fichier n'existait pas.
func _recharge(F: Dictionary) -> String:
	var scripts: Array[GDScript] = []
	for f: String in F:
		var ch := "res://" + f
		if F[f] == null:
			DirAccess.remove_absolute(ProjectSettings.globalize_path(ch))
			continue
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(ch.get_base_dir()))
		var w := FileAccess.open(ch + ".neuf", FileAccess.WRITE)      # à côté puis renommé : jamais un fichier à moitié écrit, et un fichier partagé avec une autre version ne bouge pas
		if w == null:
			return "écriture impossible : " + f
		w.store_string(F[f])
		w.close()
		DirAccess.rename_absolute(ProjectSettings.globalize_path(ch + ".neuf"), ProjectSettings.globalize_path(ch))
		if f.ends_with(".gd"):
			if ResourceLoader.has_cached(ch):
				var s: GDScript = load(ch)
				s.source_code = F[f]
				scripts.append(s)
		elif f.ends_with(".gdshader") or f.ends_with(".gdshaderinc"):
			if ResourceLoader.has_cached(ch):
				var r := load(ch)
				var n := (r as Shader).get_shader_uniform_list().size() if r is Shader else 0
				r.set("code", F[f])
				if n > 0 and (r as Shader).get_shader_uniform_list().is_empty():
					return "shader refusé : " + f
	# Un script qui hérite d'un autre se recharge après lui.
	scripts.sort_custom(func(a: GDScript, b: GDScript) -> bool: return _rang(a) < _rang(b))
	for s in scripts:
		if s.reload(true) != OK:
			return "script refusé : " + s.resource_path.trim_prefix("res://")
	var vus := {}
	var chauds: Array[Node] = []
	_visite(get_tree().root, scripts, vus, chauds)
	for s: GDScript in vus:
		if s.reload(true) != OK:
			return "un script qui en dépend est refusé : " + s.resource_path.trim_prefix("res://")
	for n in chauds:
		if is_instance_valid(n) and n.has_method("a_chaud"):
			n.call("a_chaud")
	return ""


static func _rang(s: GDScript) -> int:
	var n := 0
	var b := s.get_base_script()
	while b != null:
		n += 1
		b = b.get_base_script()
	return n


## Les objets dont le script a changé, et les scripts enfants à recharger derrière lui.
func _visite(n: Node, S: Array[GDScript], vus: Dictionary, chauds: Array[Node]) -> void:
	var s := n.get_script() as GDScript
	if s != null and n != self:
		var b := s
		while b != null:
			if b in S:
				chauds.append(n)
				if s != b and not s in S:
					vus[s] = true
				break
			b = b.get_base_script() as GDScript
	for e in n.get_children():
		_visite(e, S, vus, chauds)


func _rate(nom: String, quoi: String) -> bool:
	_dit("refusé, rien n'a bougé : " + nom, "refus")
	_etat("refusé", {"nom": nom, "faute": quoi})
	return false


func _dit(t: String, genre := "mot") -> void:
	var h := Time.get_time_dict_from_system()
	_journal.append("[color=#8b8f92]%02d:%02d[/color]  [color=#%s]%s[/color]" % [h.hour, h.minute, COULEURS[genre], t.replace("[", "(").replace("]", ")")])
	while _journal.size() > LIGNES:
		_journal.pop_front()
	_reste = 6.0
	_montre()


func _montre() -> void:
	_mot.text = "\n".join(_journal if _gardee else _journal.slice(-3)) if not _journal.is_empty() else "En direct. Rien n'a encore changé."
	_boite.visible = true
	_boite.reset_size()


func _etat(quoi: String, plus := {}) -> void:
	var c := get_viewport().get_camera_3d()
	var d := {"quoi": quoi, "num": num, "images_par_s": Engine.get_frames_per_second(), "pire_image_par_s": snappedf(1.0 / maxf(_pire, 0.001), 0.1),
		"poses": _pile.size(), "ici": [c.global_position.x, c.global_position.y, c.global_position.z] if c != null else []}
	d.merge(plus)
	var f := FileAccess.open(ou + ("/etat.json" if plus.is_empty() else "/reponse.json"), FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(d))
