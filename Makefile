QMLFORMAT ?= qmlformat
PYTHON ?= python3

.PHONY: install uninstall check lint test

install:
	./install.sh

uninstall:
	./uninstall.sh

check: lint test

lint:
	@if command -v shellcheck >/dev/null; then \
		shellcheck install.sh uninstall.sh tests/*.sh; \
	else \
		echo 'SKIP: shellcheck not found'; \
	fi
	$(PYTHON) -m json.tool manifest.json >/dev/null
	@if command -v "$(QMLFORMAT)" >/dev/null; then \
		"$(QMLFORMAT)" DisplayModes.qml >/dev/null && \
		"$(QMLFORMAT)" DisplayModesOverlay.qml >/dev/null && \
		echo 'PASS: QML parses'; \
	else \
		echo 'SKIP: Qt 6 qmlformat not found'; \
	fi

test:
	$(PYTHON) -m unittest discover -s tests -v
	bash tests/test_install.sh
