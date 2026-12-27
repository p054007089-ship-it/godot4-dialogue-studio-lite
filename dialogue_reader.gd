extends Node
## Free MIT minimal reader for Godot 4.x: plays a Dialogue Studio JSON file ("dialogue-studio/1") that only uses
## speaker, choice and end nodes. Conditions, flags and events need the Pro runner and stop the reader with a warning.
##
##   var reader := preload("res://dialogue_reader.gd").new()
##   add_child(reader)
##   reader.line.connect(func(speaker, text): print(speaker, ": ", text))
##   reader.options.connect(func(prompt, texts): print(prompt, texts))
##   reader.load_file("res://sample_dialogue.json")
##   reader.start()     # then call reader.next() after a line, reader.pick(i) after options

signal line(speaker: String, text: String)
signal options(prompt: String, texts: Array)
signal finished

var _nodes: Dictionary = {}
var _start: String = ""
var _current: String = ""


func load_file(path: String) -> bool:
	if not FileAccess.file_exists(path):
		push_error("dialogue_reader: file not found: %s" % path)
		return false
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if typeof(data) != TYPE_DICTIONARY or not data.has("nodes"):
		push_error("dialogue_reader: not a Dialogue Studio JSON file")
		return false
	_nodes.clear()
	for n in data["nodes"]:
		_nodes[n["id"]] = n
	_start = data.get("start", "")
	return _nodes.has(_start)


func start() -> void:
	_go(_start)


func next() -> void:
	var n: Dictionary = _nodes[_current]
	if n["type"] == "say":
		_go(n["next"])


func pick(index: int) -> void:
	var n: Dictionary = _nodes[_current]
	if n["type"] == "choice" and index >= 0 and index < n["choices"].size():
		_go(n["choices"][index]["next"])


func _go(id: String) -> void:
	if not _nodes.has(id):
		push_error("dialogue_reader: unknown node '%s'" % id)
		return
	_current = id
	var n: Dictionary = _nodes[id]
	match n["type"]:
		"say":
			line.emit(n.get("speaker", ""), n.get("text", ""))
		"choice":
			var texts: Array = []
			for c in n["choices"]:
				texts.append(c["text"])
			options.emit(n.get("text", ""), texts)
		"end":
			finished.emit()
		_:
			push_warning("dialogue_reader (Lite) supports speaker, choice and end nodes only; '%s' needs the Pro runner" % n["type"])
