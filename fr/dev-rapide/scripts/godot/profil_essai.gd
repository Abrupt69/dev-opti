class_name ProfilEssai
# Image réduite pour voir un geste ou chercher un trou. JAMAIS pour juger l'aspect ni la fluidité.
#
# À appeler avant de charger le monde, sinon la version lourde est préparée pour rien :
#   ProfilEssai.pose(get_viewport(), environnement, soleil)
# Avec a_la_demande = true, rien n'est dessiné tant qu'on n'appelle pas ProfilEssai.image(vue, chemin).
# Ne règle pas : la taille de la fenêtre (--resolution 640x360), les distances de détail, les ombres des lampes ajoutées après.
# Une mesure suffit ? Prendre --headless, encore moins cher.

static func pose(vue: Viewport, env: Environment, soleil: DirectionalLight3D, echelle := 0.5, a_la_demande := false) -> void:
	# la préparation des shaders suit le réglage du PROJET : donner la même valeur aux deux
	ProjectSettings.set_setting("rendering/anti_aliasing/quality/msaa_3d", Viewport.MSAA_DISABLED)
	vue.msaa_3d = Viewport.MSAA_DISABLED
	vue.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	vue.use_taa = false
	vue.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
	vue.scaling_3d_scale = echelle
	vue.positional_shadow_atlas_size = 0 # aucune ombre de lampe
	if env:
		env.ssao_enabled = false
		env.ssil_enabled = false
		env.ssr_enabled = false
		env.sdfgi_enabled = false # les quatre ensemble : le prépassage redevient simple
		env.glow_enabled = false
		env.fog_enabled = false
		env.volumetric_fog_enabled = false
		env.background_mode = Environment.BG_COLOR
		env.background_color = Color(0.55, 0.6, 0.65)
		env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
		env.ambient_light_color = Color.WHITE
		env.ambient_light_energy = 0.6
		env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	if soleil:
		soleil.shadow_enabled = false
	if a_la_demande:
		RenderingServer.render_loop_enabled = false
	print("[profil] IMAGE RÉDUITE : ne juge ni l'aspect ni la fluidité")

# Une image tout de suite. Rend faux sans fenêtre (rien n'est dessiné en --headless).
static func image(vue: Viewport, chemin: String) -> bool:
	if DisplayServer.get_name() == "headless":
		return false
	RenderingServer.force_draw()
	var im := vue.get_texture().get_image()
	return im != null and im.save_png(chemin) == OK
