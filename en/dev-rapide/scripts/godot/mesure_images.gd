class_name MesureImages
extends Node
# La fluidité jugée sur les pires images, pas sur la moyenne ; et qui est en cause : scripts, préparation du dessin ou carte.
#
#   var m := MesureImages.new(); add_child(m)
#   var r: Dictionary = await m.releve(10.0, "rue")          # pendant 10 s, sur un trajet toujours identique
#   m.garde(r, "user://avant.json")
#
# Conditions : vraie définition, synchronisation coupée (--disable-vsync), pas de --fixed-fps, machine à soi seul.
# Donne : durée médiane, 95 %, 99 % et pire de chaque image ; temps carte et temps de préparation du dessin ;
# triangles et appels séparés entre image et ombres ; pipelines préparés PENDANT la mesure (« dessin » doit rester à 0).
# Sans fenêtre (--headless), seules les durées ont un sens, et elles comptent le sommeil de 6,9 ms par image du moteur.
# Essayé en 4.7.2 sans fenêtre seulement : la première fois avec une vraie image, vérifier que « carte » n'est pas à 0.

const PIPELINES := {
	"toile": Performance.PIPELINE_COMPILATIONS_CANVAS, "maille": Performance.PIPELINE_COMPILATIONS_MESH,
	"surface": Performance.PIPELINE_COMPILATIONS_SURFACE, "dessin": Performance.PIPELINE_COMPILATIONS_DRAW,
	"specialisation": Performance.PIPELINE_COMPILATIONS_SPECIALIZATION }

func _q(l: Array, x: float) -> float:
	var t := l.duplicate(); t.sort()
	return t[mini(t.size() - 1, int(t.size() * x))] if t.size() else 0.0

func releve(secondes: float, nom := "") -> Dictionary:
	if not is_inside_tree(): await tree_entered
	var vue := get_viewport(); var rid := vue.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid, true)
	await get_tree().process_frame
	await get_tree().process_frame
	var avant := {}
	for p in PIPELINES: avant[p] = Performance.get_monitor(PIPELINES[p])
	var images := []; var carte := []; var dessin := []; var pire := 0.0; var pire_a := 0.0
	var debut := Time.get_ticks_usec(); var t := debut
	while t - debut < secondes * 1e6:
		await get_tree().process_frame
		var n := Time.get_ticks_usec(); var ms := (n - t) / 1000.0; t = n
		images.append(ms)
		carte.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
		dessin.append(RenderingServer.viewport_get_measured_render_time_cpu(rid) + RenderingServer.get_frame_setup_time_cpu())
		if ms > pire: pire = ms; pire_a = (n - debut) / 1e6
	RenderingServer.viewport_set_measure_render_time(rid, false)
	var r := { "nom": nom, "images": images.size(), "mediane": _q(images, 0.5), "p95": _q(images, 0.95), "p99": _q(images, 0.99), "pire": pire, "pire_a_s": pire_a,
		"carte": _q(carte, 0.5), "dessin": _q(dessin, 0.5), "pipelines": {},
		"triangles_image": vue.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME),
		"triangles_ombres": vue.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME),
		"appels_image": vue.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME),
		"appels_ombres": vue.get_render_info(Viewport.RENDER_INFO_TYPE_SHADOW, Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME) }
	for p in PIPELINES: r.pipelines[p] = Performance.get_monitor(PIPELINES[p]) - avant[p]
	print("[images] %s : %d images ; médiane %.2f ms, 95 %% %.2f, 99 %% %.2f, pire %.2f (à %.1f s)" % [nom, images.size(), r.mediane, r.p95, r.p99, pire, pire_a])
	print("[images] carte %.2f ms, préparation du dessin %.2f ms ; triangles image %d, ombres %d ; appels image %d, ombres %d ; pipelines %s" % [r.carte, r.dessin, r.triangles_image, r.triangles_ombres, r.appels_image, r.appels_ombres, r.pipelines])
	return r

func garde(r: Dictionary, chemin: String) -> void:
	var f := FileAccess.open(chemin, FileAccess.WRITE)
	if f: f.store_string(JSON.stringify(r, "\t"))
	else: push_error("impossible d'écrire " + chemin)
