.PHONY: demo scan serve grafico testes assets ajuda

demo:
	PYTHONDONTWRITEBYTECODE=1 ./bin/ara444 demo

scan:
	PYTHONDONTWRITEBYTECODE=1 ./bin/ara444 scan $(PASTA)

serve:
	PYTHONDONTWRITEBYTECODE=1 ./bin/ara444 serve

grafico:
	PYTHONDONTWRITEBYTECODE=1 ./bin/ara444 grafico

testes:
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v

assets:
	PYTHONDONTWRITEBYTECODE=1 python3 tools/make_assets.py

ajuda:
	./bin/ara444 help
