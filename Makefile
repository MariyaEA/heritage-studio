.PHONY: film radio demo validate test reference keyframes narration assemble check-ffmpeg
film:
	python -m pipeline.runner film
radio:
	python -m pipeline.runner radio
demo:
	python -m pipeline.runner film --demo
validate:
	python -m pipeline.runner validate
reference:
	python -m pipeline.runner reference
keyframes:
	python -m pipeline.runner keyframes
narration:
	python -m pipeline.runner narration
assemble:
	python -m pipeline.runner assemble
check-ffmpeg:
	python -m pipeline.runner check-ffmpeg
test:
	python -m pytest -q

