default: gui.py
	python3 gui.py

diagram: diagram.gv
	dot -Tsvg $< -o svg/diagram.svg
