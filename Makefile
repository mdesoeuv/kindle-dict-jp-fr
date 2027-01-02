# The Kindle Publishing Guidelines recommend -c2 (huffdic compression),
# but it is excruciatingly slow. That's why -c1 is selected by default.
COMPRESSION ?= 1

# The language of the definitions, as a JMdict xml:lang code: fre for French,
# eng for the English dictionaries of jmdict-kindle. It can't be called LANG,
# which is the locale.
GLOSS_LANG ?= fre

# When to show the English senses in another language, marked [en]: only for
# the entries with no sense in that language (fallback), also after those
# senses if there are fewer of them than of English ones (partial), or always
# after them (always).
ENGLISH ?= fallback

# The glosses of JMdict in the language that are left out, because two models
# found them wrong (see complement.py). Empty to show them all.
ifeq ($(GLOSS_LANG), fre)
	REJECTED ?= complements/rejets.fre.tsv
endif

# The definitions from the Wiktionary for the entries with no sense in the
# language, marked [wikt] (see complement.py). Empty for none.
ifeq ($(GLOSS_LANG), fre)
	COMPLEMENT ?= complements/wiktionnaire.fre.tsv
endif

# The definitions that a model accepted against the English senses, for the
# entries that still have none in the language, marked with their source,
# [jibiki] or [wikt] (see complement.py). Empty for none.
ifeq ($(GLOSS_LANG), fre)
	JUDGED ?= complements/juge.fre.tsv
endif

# The translations of the English senses that a model wrote and another one
# accepted, for the entries that still have no definition in the language,
# marked [ia] (see complement.py). Empty for none.
ifeq ($(GLOSS_LANG), fre)
	TRANSLATED ?= complements/traduction.fre.tsv
endif

# Sets the max example sentences per entry (jmdict.mobi and combined.mobi).
# None by default: the Tatoeba sentences are translated into English.
SENTENCES ?= 0

# This flag determines whether only good and verified sentences are used in the
# dictionary. Set it to TRUE if you only want those sentences.
ONLY_CHECKED_SENTENCES ?= FALSE

# If true adds pronunciations to entries.
PRONUNCIATIONS ?= TRUE

# If true adds additional information to entries.
ADDITIONAL_INFO ?= TRUE

# Fail fast and retry on stalled or refused connections, instead of hanging
# on wget's default 15-minute read timeout and 20 tries.
WGET ?= wget -nv --timeout=30 --tries=3 --retry-connrefused

# EDRDG's documented https://ftp.edrdg.org/ URL has a certificate for
# www.edrdg.org only, so use that host instead.
EDRDG_URL ?= https://www.edrdg.org/pub/Nihongo
TATOEBA_URL ?= https://downloads.tatoeba.org/exports

# Download $(1) into the target through a temporary file, so that a failed
# download never leaves a truncated file behind. If the download fails but an
# older copy of the target exists (for example, one restored from the CI
# cache and refreshed with `make -B`), keep using it with a warning.
download = $(WGET) -O $@.tmp $(1) && mv $@.tmp $@ || { rm -f $@.tmp; test -s $@ && echo "warning: failed to download $(1); using the existing $@" >&2; }

ifeq ($(PRONUNCIATIONS), TRUE)
	FLAGS += -p
endif

ifeq ($(ADDITIONAL_INFO), TRUE)
	FLAGS += -i
endif

SENTENCE_FLAGS = -s $(SENTENCES)
ifneq ($(ONLY_CHECKED_SENTENCES), TRUE)
	SENTENCE_FLAGS += -a
endif

# The Tatoeba downloads are only needed for the sentences.
ifneq ($(SENTENCES), 0)
	SENTENCE_FILES = sentences.tar.bz2 jpn_indices.tar.bz2
endif

# The English-only JMdict, or the one with all languages.
ifeq ($(GLOSS_LANG), eng)
	JMDICT = JMdict_e.gz
else
	JMDICT = JMdict.gz
	FLAGS += --lang $(GLOSS_LANG) --english $(ENGLISH)
	CHECK_FLAGS += --english $(ENGLISH)
endif

ifneq ($(REJECTED),)
	FLAGS += --rejected $(REJECTED)
	CHECK_FLAGS += --rejected $(REJECTED)
endif

ifneq ($(COMPLEMENT),)
	FLAGS += --complement $(COMPLEMENT)
	CHECK_FLAGS += --complement $(COMPLEMENT)
endif

ifneq ($(JUDGED),)
	FLAGS += --judged $(JUDGED)
	CHECK_FLAGS += --judged $(JUDGED)
endif

ifneq ($(TRANSLATED),)
	FLAGS += --translated $(TRANSLATED)
	CHECK_FLAGS += --translated $(TRANSLATED)
endif

# The front matter of the combined dictionary, as in labels.py.
ifeq ($(GLOSS_LANG), fre)
	COMBINED_FRONTMATTER = Combined-Frontmatter.fr.html
else
	COMBINED_FRONTMATTER = Combined-Frontmatter.html
endif

PYTHON3 ?= python3
KINDLEGEN ?= ./kindlegen

all: jmdict.mobi jmnedict.mobi combined.mobi

cache:
	mkdir $@

# Note that kindlegen was officially replaced by Kindle Previewer
KINDLEGEN_SHA256 = 9828db5a2c8970d487ada2caa91a3b6403210d5d183a7e3849b1b206ff042296

# Order-only, so that the directory's timestamp doesn't trigger a re-download.
# The download is checked against KINDLEGEN_SHA256 before it is used.
cache/kindlegen_linux_2.6_i386_v2_9.tar.gz: | cache
	$(WGET) -O $@.tmp https://www.dropbox.com/s/dl/vvg1n3mu04fdkoh
	echo "$(KINDLEGEN_SHA256)  $@.tmp" | sha256sum -c -
	mv $@.tmp $@

# See also https://wiki.mobileread.com/wiki/KindleGen
kindlegen: cache/kindlegen_linux_2.6_i386_v2_9.tar.gz
	tar -xzf $< $@
	touch $@

JMdict_e.gz:
	$(call download,$(EDRDG_URL)/$@)

# The same with the glosses in all languages, for jmdict.py --lang.
JMdict.gz:
	$(call download,$(EDRDG_URL)/$@)

JMnedict.xml.gz:
	$(call download,$(EDRDG_URL)/$@)

sentences.tar.bz2:
	$(call download,$(TATOEBA_URL)/$@)

jpn_indices.tar.bz2:
	$(call download,$(TATOEBA_URL)/$@)

jmdict.opf: $(JMDICT) $(REJECTED) $(COMPLEMENT) $(JUDGED) $(TRANSLATED) $(SENTENCE_FILES) style.css JMdict-frontmatter.html
	$(PYTHON3) jmdict.py $(SENTENCE_FLAGS) -d j $(FLAGS)

jmnedict.opf: JMnedict.xml.gz style.css JMnedict-Frontmatter.html
	$(PYTHON3) jmdict.py -d n $(FLAGS)

# kindlegen refuses a book whose uncompressed text is over about 325 MiB
# (about 550 MB of entry HTML), with "E23026: The maximum book size we support
# is 650 MB" and exit status 2, so the build fails loudly.  The 650 MB seems to
# count each character as 2 bytes; the .mobi itself is under 180 MB at that
# point.  As of 2026-12, combined.mobi has about 163 MiB of text with all of
# the features of jmdict.mobi, half the limit.  Until then it left out
# pronunciations, additional info and unchecked sentences, and had at most 2
# sentences per entry, for size reasons that no longer apply (see commits
# b72a48c, 52429ea and 8dfb7be, and PR #7).
combined.opf: $(JMDICT) JMnedict.xml.gz $(REJECTED) $(COMPLEMENT) $(JUDGED) $(TRANSLATED) $(SENTENCE_FILES) style.css $(COMBINED_FRONTMATTER)
	$(PYTHON3) jmdict.py $(SENTENCE_FLAGS) -d c $(FLAGS)

%.mobi: %.opf kindlegen
	$(KINDLEGEN) $< -c$(COMPRESSION) -verbose -dont_append_source -o $@

# A short Japanese book for checking the dictionaries on a device (see
# tests/device/sample.html, or sample.fr.html for the French dictionaries).
# kindlegen writes it next to the .opf, and exits with status 1 for warnings
# only, such as the missing cover.
ifeq ($(GLOSS_LANG), fre)
  SAMPLE = tests/device/sample.fr
else
  SAMPLE = tests/device/sample
endif

sample.mobi: $(SAMPLE).opf $(SAMPLE).html kindlegen
	$(KINDLEGEN) $< -dont_append_source -o $@ || test $$? -eq 1
	mv tests/device/$@ $@

# Check every definition of combined.opf's entry files against the sources
# (see fidelity.py), and count the entries in each language.
check: combined.opf
	$(PYTHON3) fidelity.py --lang $(GLOSS_LANG) --jmdict $(JMDICT) $(CHECK_FLAGS) combined

test:
	$(PYTHON3) -m pytest tests

# Needs pytest-cov. Writes an HTML report to htmlcov/, or coverage.xml for
# Codecov when running in GitHub Actions.
ifeq ($(GITHUB_ACTIONS),true)
COVERAGE_REPORT = xml
else
COVERAGE_REPORT = html
endif

coverage:
	$(PYTHON3) -m pytest --cov --cov-report=term-missing --cov-report=$(COVERAGE_REPORT) tests

clean:
	rm -rf *.opf entry-*.html *cover.jpg *.tar.bz2 *.gz *.csv *cover.png *.tmp *.zip cache .coverage coverage.xml htmlcov

clean_all: clean
	rm -rf *.mobi

.PHONY: all check test coverage clean
