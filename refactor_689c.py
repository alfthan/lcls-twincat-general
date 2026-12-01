"""One-off refactor helper for task #689 (device FB interface structs), part 3.

FB_EL6_Com: command/status terminals move into ST_EL6_Com_Interface, passed as
one VAR_IN_OUT. The two EL6 process-data images stay separate VAR_IN_OUT
parameters because they are hardware images that must be linked.
"""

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


def replace_n(text, old, new, count, label):
    assert text.count(old) == count, "%s: %d occurrences" % (label, text.count(old))
    return text.replace(old, new)


P = "LCLSGeneral/LCLSGeneral/POUs/Hardware/FB_EL6_Com.TcPOU"
text = read(P)

OLD_DECL = """FUNCTION_BLOCK FB_EL6_Com
(*
    Communicate with a serial device connected to an EL6XXX
    2019-10-09 Zachary Lentz and Jackson Sheppard

    May contain assumptions about the device we wrote it for, potentially will need to be adjusted
*)
VAR_INPUT
    // Command to send to the serial device
    {attribute 'pytmc' := '
        pv: CMD
        io: io
    '}
    sCmd: STRING;

    // Pulse this to TRUE and back to FALSE when it's time to send
    {attribute 'pytmc' := '
        pv: SEND
        io: io
    '}
    bSend: BOOL;

    // Any static prefix to add before every sent message
    sSendPrefix: STRING;
    // Any static suffix to add after every sent message
    sSendSuffix: STRING;
    // Any static prefix to strip off of every recieved message
    sRecvPrefix: STRING;
    // Any static suffic to strip off of every recieved message
    sRecvSuffix: STRING;
    tTimeout: TIME := T#1S;
END_VAR
VAR_IN_OUT
    stIn_EL6: EL6inData22B;
    stOut_EL6: EL6outData22B;
END_VAR
VAR_OUTPUT
    // The response recieved from the serial device
    {attribute 'pytmc' := '
        pv: RESP
        io: input
    '}
    sResponse: STRING;

    // This is set to TRUE after recieving a response
    {attribute 'pytmc' := '
        pv: DONE
        io: input
    '}
    bDone: BOOL;

    {attribute 'pytmc' := '
        pv: ERR:SER
        io: input
    '}
    eSerialLineErrorID: ComError_t;

    {attribute 'pytmc' := '
        pv: ERR:SEND
        io: input
    '}
    eSendErrorID: ComError_t;

    {attribute 'pytmc' := '
        pv: ERR:RECV
        io: input
    '}
    eRecvErrorID: ComError_t;
END_VAR
"""

NEW_DECL = """FUNCTION_BLOCK FB_EL6_Com
(*
    Communicate with a serial device connected to an EL6XXX
    2019-10-09 Zachary Lentz and Jackson Sheppard

    May contain assumptions about the device we wrote it for, potentially will need to be adjusted

    Usage:
        stCom  : ST_EL6_Com_Interface; // command and status of the link
        stIn   : EL6inData22B;         // EL6 receive process data image
        stOut  : EL6outData22B;        // EL6 send process data image
        fbCom  : FB_EL6_Com;
        ...
        stCom.sCmd := 'Q';
        stCom.bSend := TRUE;           // pulse TRUE to send, the block clears it
        fbCom(iq_stCom := stCom, stIn_EL6 := stIn, stOut_EL6 := stOut);
        // Reply and errors are read back from the same struct:
        xDone := stCom.bDone;
        sResp := stCom.sResponse;

    Objectives:
        - One VAR_IN_OUT interface struct carries every command and status
          field, so a caller wires one struct instead of a sprawl of terminals.
        - Only the two EL6 process-data images stay separate VAR_IN_OUT
          parameters: they are hardware images that must be linked to the
          terminal, so they cannot live inside the interface struct.
        - Every transaction is bounded: the receive step times out after
          tTimeout and reports the failure through the error ids.

    History:
        2019-10-09  Zachary Lentz and Jackson Sheppard - original block
        2026-12-01  Interface refactor: the sCmd/bSend/sSendPrefix/sSendSuffix/
                    sRecvPrefix/sRecvSuffix/tTimeout inputs and the sResponse/
                    bDone/eSerialLineErrorID/eSendErrorID/eRecvErrorID outputs
                    were replaced by the single ST_EL6_Com_Interface struct,
                    used as the sole command/status VAR_IN_OUT interface.
*)
VAR_IN_OUT
    // Complete command and status interface (see ST_EL6_Com_Interface)
    iq_stCom: ST_EL6_Com_Interface;
    // EL6 receive process data image, linked to the terminal
    stIn_EL6: EL6inData22B;
    // EL6 send process data image, linked to the terminal
    stOut_EL6: EL6outData22B;
END_VAR
"""

text = replace_once(text, OLD_DECL, NEW_DECL, "el6 declaration")

# ------------------------------------------------------------ implementation
text = replace_once(
    text,
    "<Implementation>\n      <ST><![CDATA[fbEL6Ctrl(",
    "<Implementation>\n      <ST><![CDATA[// Guard against an unassigned interface reference before touching any member\n"
    "IF NOT __ISVALIDREF(iq_stCom) THEN\n"
    "    RETURN;\n"
    "END_IF\n"
    "\n"
    "fbEL6Ctrl(",
    "el6 guard",
)

text = replace_once(
    text,
    "    ErrorID=> eSerialLineErrorID,",
    "    ErrorID=> iq_stCom.eSerialLineErrorID,",
    "el6 serial error id",
)

text = replace_once(
    text,
    "IF bSend THEN\n    nStep := 10;\n    bSend := FALSE;\n    bDone := FALSE;\nEND_IF",
    "IF iq_stCom.bSend THEN\n"
    "    nStep := 10;\n"
    "    iq_stCom.bSend := FALSE;\n"
    "    iq_stCom.bDone := FALSE;\n"
    "END_IF",
    "el6 send trigger",
)

text = replace_once(
    text,
    "sStringToSend := CONCAT(sSendPrefix, CONCAT(sCmd, sSendSuffix));",
    "sStringToSend := CONCAT(iq_stCom.sSendPrefix, CONCAT(iq_stCom.sCmd, iq_stCom.sSendSuffix));",
    "el6 send string",
)

text = replace_n(
    text,
    "Error=> eSendErrorID);",
    "Error=> iq_stCom.eSendErrorID);",
    2,
    "el6 send error ids",
)

text = replace_once(
    text,
    "Prefix:= sRecvPrefix,",
    "Prefix:= iq_stCom.sRecvPrefix,",
    "el6 recv prefix",
)
text = replace_once(
    text,
    "Suffix:= sRecvSuffix,",
    "Suffix:= iq_stCom.sRecvSuffix,",
    "el6 recv suffix",
)
text = replace_once(
    text,
    "Timeout:= tTimeout,",
    "Timeout:= iq_stCom.tTimeout,",
    "el6 timeout",
)
text = replace_once(
    text,
    "Error=> eRecvErrorID,",
    "Error=> iq_stCom.eRecvErrorID,",
    "el6 recv error id",
)
text = replace_once(
    text,
    "sResponse := sReceivedString;",
    "iq_stCom.sResponse := sReceivedString;",
    "el6 response",
)
text = replace_once(
    text,
    "bDone := TRUE;\n                nStep := 0;",
    "iq_stCom.bDone := TRUE;\n                nStep := 0;",
    "el6 done",
)

write(P, text)
print("FB_EL6_Com rewritten")
