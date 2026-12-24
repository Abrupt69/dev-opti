extends SceneTree
# Combien coûte la compilation des scripts au lancement, et lequel tire tous les autres ?
#   godot --headless --path <projet> -s /chemin/duree_scripts.gd -- res://main.gd [res://autre.gd ...]
# Les scripts sont chargés dans l'ordre donné : un script déjà tiré par le précédent affiche presque 0.
# Donc : commencer par le script principal pour le total, puis relancer en mettant un suspect en premier.
# Passer --main-pack jeu.pck au lieu de --path pour comparer avec un paquet exporté.
# Trois passages au moins, en alternant ce que l'on compare ; le premier lancement après un redémarrage est plus lent.
func _init() -> void:
	print("[scripts] moteur prêt en %d ms" % Time.get_ticks_msec())
	var rate := false
	for f in OS.get_cmdline_user_args():
		var t := Time.get_ticks_usec(); var m := OS.get_static_memory_usage()
		var s := ResourceLoader.load(f) as Script
		var bon := s != null and s.can_instantiate()
		rate = rate or not bon
		print("[scripts] %7.1f ms  %6.1f Mo  %s%s" % [(Time.get_ticks_usec() - t) / 1000.0, (OS.get_static_memory_usage() - m) / 1048576.0, f, "" if bon else "   RATÉ"])
	print("FINI"); quit(1 if rate else 0)
