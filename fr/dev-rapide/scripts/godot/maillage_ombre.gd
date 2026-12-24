class_name MaillageOmbre
# Maillage réservé aux ombres et au prépassage simple : mêmes triangles, sommets de même position fusionnés.
#
# Pour qui : les ArrayMesh fabriqués par le code. Ceux importés par l'éditeur en ont déjà un (option « Create Shadow Meshes »).
# Sert seulement si la matière garde la matière d'ombre commune du moteur : faces arrière cachées, pas de discard ni de
# découpe alpha, pas d'écriture de VERTEX ni de POSITION, pas de coordonnées monde.
# Refuse (rend Vector2i.ZERO, rien n'est posé) : surface sans index, autre chose que des triangles, os ou formes mélangées.
# Lent en GDScript : à faire une fois, à la fabrication du modèle, puis garder le résultat dans le .res.
# Usage : var r := MaillageOmbre.pose(maille)      -> (sommets avant, sommets après)
# Contrôle : godot --headless --path <projet> -s res://maillage_ombre_controle.gd

static func pose(m: ArrayMesh) -> Vector2i:
	if m.get_blend_shape_count() > 0:
		return Vector2i.ZERO
	var o := ArrayMesh.new()
	var avant := 0
	var apres := 0
	for s in m.get_surface_count():
		var a := m.surface_get_arrays(s)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		if m.surface_get_primitive_type(s) != Mesh.PRIMITIVE_TRIANGLES or a[Mesh.ARRAY_INDEX] == null or a[Mesh.ARRAY_BONES] != null:
			return Vector2i.ZERO
		var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		if ix.is_empty():
			return Vector2i.ZERO
		var vus := {}
		var neuf := PackedVector3Array()
		var renvoi := PackedInt32Array()
		renvoi.resize(v.size())
		for i in v.size():
			var k: int = vus.get(v[i], -1)
			if k < 0:
				k = neuf.size()
				vus[v[i]] = k
				neuf.append(v[i])
			renvoi[i] = k
		for i in ix.size():
			ix[i] = renvoi[ix[i]]
		var b := []
		b.resize(Mesh.ARRAY_MAX)
		b[Mesh.ARRAY_VERTEX] = neuf
		b[Mesh.ARRAY_INDEX] = ix
		o.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, b)
		avant += v.size()
		apres += neuf.size()
	m.shadow_mesh = o
	return Vector2i(avant, apres)
