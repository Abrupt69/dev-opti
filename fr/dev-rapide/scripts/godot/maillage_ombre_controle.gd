extends SceneTree
# Contrôle de maillage_ombre.gd, sans image : mêmes triangles, refus des cas non prévus, temps de fabrication.
#   godot --headless --path <projet> -s res://maillage_ombre_controle.gd      (les deux fichiers côte à côte)
const M := preload("maillage_ombre.gd")
var rates := 0

func ok(nom: String, vrai: bool) -> void:
	print("bon  " if vrai else "RATÉ ", nom)
	rates += 0 if vrai else 1

func memes(m: ArrayMesh) -> bool:
	for s in m.get_surface_count():
		var a := m.surface_get_arrays(s); var b := m.shadow_mesh.surface_get_arrays(s)
		if a[Mesh.ARRAY_INDEX].size() != b[Mesh.ARRAY_INDEX].size(): return false
		for i in a[Mesh.ARRAY_INDEX].size():
			if a[Mesh.ARRAY_VERTEX][a[Mesh.ARRAY_INDEX][i]] != b[Mesh.ARRAY_VERTEX][b[Mesh.ARRAY_INDEX][i]]: return false
	return true

func grille(n: int) -> Array: # n x n carrés à quatre sommets chacun
	var v := PackedVector3Array(); var x := PackedInt32Array()
	for i in n:
		for j in n:
			var k := v.size()
			v.append_array([Vector3(i, 0, j), Vector3(i + 1, 0, j), Vector3(i + 1, 0, j + 1), Vector3(i, 0, j + 1)])
			x.append_array([k, k + 1, k + 2, k, k + 2, k + 3])
	var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = v; a[Mesh.ARRAY_INDEX] = x
	return a

func _init() -> void:
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, BoxMesh.new().get_mesh_arrays())
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, grille(150))
	var t := Time.get_ticks_usec(); var r := M.pose(m); t = Time.get_ticks_usec() - t
	ok("cube et grille : %d sommets -> %d en %.0f ms" % [r.x, r.y, t / 1000.0], r == Vector2i(24 + 90000, 8 + 151 * 151))
	ok("mêmes triangles, dans le même ordre", memes(m))
	var a := grille(2); a[Mesh.ARRAY_INDEX] = null; m = ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	ok("sans index : refusé, rien de posé", M.pose(m) == Vector2i.ZERO and m.shadow_mesh == null)
	print("FINI ", "bon" if rates == 0 else "RATÉ"); quit(1 if rates else 0)
