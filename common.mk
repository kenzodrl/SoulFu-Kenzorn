.PHONY: data languages

# LAN assets are intentionally checked in; regenerate only explicitly.
languages: | $(SLC)
	@for f in $(LANTXT); do $(SLC) --to-lan "$f" -o "$(DATADIR)/$(basename "$f" .txt).LAN" || exit $?; done

SDP = sdp/sdp
SLC = slc/slc
SSC = ssc/ssc

DATAFILE = datafile.sdf
DATADIR = datadir

LANTXT = $(wildcard language/*.txt)
LANFILES = $(patsubst language/%.txt,$(DATADIR)/%.LAN, $(LANTXT))

SCRIPTSRC = $(wildcard $(DATADIR)/*.SRC)
SCRIPTRUN = $(SCRIPTSRC:.SRC=.RUN)

DATAEXT = DAT DDD JPG MUS OGG PCX SRC SRF TXT LAN
DATADEP = $(foreach ext,$(DATAEXT),$(wildcard $(DATADIR)/*.$(ext))) $(SCRIPTRUN)

data: $(DATAFILE)

languages: | $(SLC)
	@for f in $(LANTXT); do $(SLC) --to-lan "$f" -o "$(DATADIR)/$(basename "$f" .txt).LAN" || exit $?; done

clean:
	rm -rf $(TARGET) $(TARGET).exe $(DATAFILE) $(SCRIPTRUN) resource.res

# TBD: ssc should compile only things that changed since last build
$(DATAFILE): $(DATADEP) | $(SDP)
	$(SDP) -p -n -i $(DATADIR) -o $(DATAFILE)

$(SCRIPTRUN) &: $(SCRIPTSRC) | $(SSC)
	$(SSC) -c -i $(DATADIR)

$(SDP): | sdp
	make -C sdp

$(SLC): | slc
	make -C slc

$(SSC): | ssc
	make -C ssc
