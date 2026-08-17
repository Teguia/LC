.PHONY: manifest verify quick full clean-smoke paper
manifest:
	python3 verify_manifest.py
verify:
	python3 run_all.py verify
quick:
	python3 run_all.py quick
full:
	python3 run_all.py full
clean-smoke:
	python3 run_all.py clean-smoke
paper:
	PYTHONPATH=src python3 experiments/make_paper_outputs.py
