PREFIX ?= $(HOME)/.local

.PHONY: install uninstall test editor simulator example

install:
	@mkdir -p "$(PREFIX)/bin"
	@if [ -e "$(PREFIX)/bin/pubjail" ] && [ ! -L "$(PREFIX)/bin/pubjail" ]; then echo "$(PREFIX)/bin/pubjail exists and is not a link"; exit 1; fi
	@ln -sfn "$(CURDIR)/bin/pubjail$$([ "$$(uname)" = Linux ] && echo -linux)" "$(PREFIX)/bin/pubjail"
	@echo "Linked $(PREFIX)/bin/pubjail"
	@case ":$$PATH:" in *":$(PREFIX)/bin:"*) ;; *) echo "Add $(PREFIX)/bin to your PATH to use it" ;; esac

uninstall:
	@if [ -L "$(PREFIX)/bin/pubjail" ]; then rm "$(PREFIX)/bin/pubjail"; echo "Removed $(PREFIX)/bin/pubjail"; fi

test:
	@if [ "$$(uname)" = Linux ]; then /usr/bin/python3 -I test/files.py && /usr/bin/python3 -I test/folders.py && /usr/bin/python3 -I test/emulator.py && /usr/bin/python3 -I test/proxy.py && /usr/bin/python3 -I test/linux.py; else test/run.sh; fi

editor:
	@/usr/bin/python3 -I test/editor/all.py

simulator:
	@/usr/bin/python3 -I test/simulator.py

example:
	@example/run.sh
