PREFIX ?= $(HOME)/.local

.PHONY: install uninstall test example

install:
	@mkdir -p "$(PREFIX)/bin"
	@if [ -e "$(PREFIX)/bin/pubjail" ] && [ ! -L "$(PREFIX)/bin/pubjail" ]; then echo "$(PREFIX)/bin/pubjail exists and is not a link"; exit 1; fi
	@ln -sfn "$(CURDIR)/bin/pubjail" "$(PREFIX)/bin/pubjail"
	@echo "Linked $(PREFIX)/bin/pubjail"
	@case ":$$PATH:" in *":$(PREFIX)/bin:"*) ;; *) echo "Add $(PREFIX)/bin to your PATH to use it" ;; esac

uninstall:
	@if [ -L "$(PREFIX)/bin/pubjail" ]; then rm "$(PREFIX)/bin/pubjail"; echo "Removed $(PREFIX)/bin/pubjail"; fi

test:
	@test/run.sh

example:
	@example/run.sh
