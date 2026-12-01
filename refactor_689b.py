"""One-off refactor helper for task #689 (device FB interface structs), part 2."""

import io
import os

REPO = os.path.dirname(os.path.abspath(__file__))


def read(rel):
    with io.open(os.path.join(REPO, rel), encoding="utf-8") as fh:
        return fh.read().replace("\r\n", "\n")


def write(rel, text):
    with io.open(os.path.join(REPO, rel), "w", encoding="utf-8", newline="") as fh:
        fh.write(text.replace("\n", "\r\n"))


def replace_once(text, old, new, label):
    assert text.count(old) == 1, "%s: %d occurrences" % (label, text.count(old))
    return text.replace(old, new)


# ------------------------------------------- FB_ECATAutoRestart method default
P_ECAT = "LCLSGeneral/LCLSGeneral/POUs/Hardware/FB_ECATAutoRestart.TcPOU"
text = read(P_ECAT)
text = replace_once(
    text,
    "    // Failed state-change attempts allowed before the block stops trying\n"
    "    nMaxErrorCount          : INT;\n",
    "    // Failed state-change attempts allowed before the block stops trying\n"
    "    // (default matches ST_ECATAutoRestart_Interface.nMaxErrorCount)\n"
    "    nMaxErrorCount          : INT := 5;\n",
    "ecat method default",
)
write(P_ECAT, text)

# ------------------------------------------------------- FB_ECATAutoRestart_Test
P_TEST = "LCLSGeneral/LCLSGeneral/POUs/Tests/FB_ECATAutoRestart_Test.TcPOU"
text = read(P_TEST)

text = replace_once(
    text,
    "VAR\n    fbECATAutoRestart : FB_ECATAutoRestart;\n",
    "VAR\n"
    "    fbECATAutoRestart : FB_ECATAutoRestart;\n"
    "    // Command and status interface of the block under test; the block keeps a\n"
    "    // reference to it, so it lives here and not inside a test method\n"
    "    stEcatAutoRestart : ST_ECATAutoRestart_Interface;\n",
    "test suite struct",
)

OLD_BAD = """METHOD TestBadAddressExpectError
VAR_INPUT
END_VAR
VAR
    bError\t\t\t\t: BOOL;
    bErrorId\t\t\t: UDINT;
    nIndex\t\t\t\t: INT;
END_VAR
"""
NEW_BAD = """METHOD TestBadAddressExpectError
VAR_INPUT
END_VAR
VAR
    bError\t\t\t\t: BOOL;
    bErrorId\t\t\t: UDINT;
    nIndex\t\t\t\t: INT;
END_VAR
"""
text = replace_once(text, OLD_BAD, NEW_BAD, "bad address declaration")

OLD_BAD_BODY = """    fbECATAutoRestart(sNetId:='1.0.0.0.1',
                    nSlaveAddr:=11101,
                    bEnable:= TRUE,
                    bError=>bError,
                    nErrorId=>bErrorId);
"""
NEW_BAD_BODY = """    stEcatAutoRestart.sNetId := '1.0.0.0.1';
    stEcatAutoRestart.nSlaveAddr := 11101;
    stEcatAutoRestart.bEnable := TRUE;

    fbECATAutoRestart(iq_stEcatAutoRestart := stEcatAutoRestart);

    bError := stEcatAutoRestart.bError;
    bErrorId := stEcatAutoRestart.nErrorId;
"""
text = replace_once(text, OLD_BAD_BODY, NEW_BAD_BODY, "bad address body")

write(P_TEST, text)
print("FB_ECATAutoRestart_Test rewritten")
