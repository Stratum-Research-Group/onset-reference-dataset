CC ?= gcc
CFLAGS ?= -O3 -march=native -Wall
all: build/onset_a build/onset_b
build/onset_a: code/onset_a.c
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ $< -lm
build/onset_b: code/onset_b.c
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ $< -lm
build/verify_c: code/verify_c.c
	@mkdir -p build
	$(CC) $(CFLAGS) -o $@ $< -lm
verify: build/verify_c
smoke: all verify
	sh code/smoke_test.sh
two_colour: all
	sh run_two_colour.sh
three_colour: all
	sh run_three_colour.sh
toolkit:
	python3 code/toolkit.py
sample:
	python3 code/sample_certificates.py
clean:
	rm -rf build out

.PHONY: all two_colour three_colour toolkit verify smoke sample clean
