extends SceneTree
func _initialize() -> void:
	_va.call_deferred()
func _recharge(ch: String) -> String:
	var t0 := Time.get_ticks_usec()
	var s: GDScript = load(ch)
	var avant := s.source_code
	s.source_code = FileAccess.get_file_as_string(ch)
	var e := s.reload(true)
	if e != OK:
		s.source_code = avant
		return "refusé (%d), retour à l'ancien : %d" % [e, s.reload(true)]
	return "ok en %.1f ms" % ((Time.get_ticks_usec() - t0) / 1000.0)
func _ecris(ch: String, a: String, b: String) -> void:
	var t := FileAccess.get_file_as_string(ch).replace(a, b)
	var f := FileAccess.open(ch, FileAccess.WRITE); f.store_string(t); f.close()
func _va() -> void:
	var L := []
	var sc: GDScript = load("res://mort.gd")
	for k in 40:
		var n: Node3D = sc.new(); root.add_child(n); n.vie = 37 + k; L.append(n)
	sc.set("total", 5)
	for k in 30: await process_frame
	var m: Node3D = L[3]
	print("avant : ", m.call("dit"), " vie ", m.vie, " x ", snappedf(m.position.x, 0.01), " static ", sc.get("total"))
	_ecris("res://mort.gd", '"ancien"', '"nouveau"'); _ecris("res://mort.gd", "PAS := 1.0", "PAS := 5.0"); _ecris("res://mort.gd", "var vitesse := 1.0", "var vitesse := 1.0\nvar neuf := 7")
	print("rechargé : ", _recharge("res://mort.gd"))
	var x := m.position.x
	for k in 30: await process_frame
	print("après : ", m.call("dit"), " vie ", m.vie, " avance ", snappedf(m.position.x - x, 0.01), " m en une demi-seconde, variable ajoutée ", m.get("neuf"), " static ", sc.get("total"))
	_ecris("res://mort.gd", "return \"nouveau\"", "return nouveau(")
	print("faute exprès : ", _recharge("res://mort.gd"), " ; le mort répond ", m.call("dit"), " vie ", m.vie)
	var sh: Shader = load("res://lum.gdshader")
	_ecris("res://lum.gdshader", "force = 1.0", "force = 1.0; uniform float neuf = 2.0")
	sh.code = FileAccess.get_file_as_string("res://lum.gdshader")
	print("shader : ", sh.get_shader_uniform_list().map(func(d: Dictionary) -> String: return d.name))
	print("FINI"); quit(0)
