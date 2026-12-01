"""One-off refactor helper for task #689 (device FB interface structs), part 4.

FB_XKoyoPLCModbus: command/status terminals move into
ST_XKoyoPLCModbus_Interface, passed as one VAR_IN_OUT.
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


P = "LCLSGeneral/LCLSGeneral/POUs/Functions/FB_XKoyoPLCModbus.TcPOU"
text = read(P)

OLD_INPUTS = """
VAR_INPUT
    i_tRetryTime : TIME := T#10S; //Retry time if modbus transaction fails
    i_sIPAddr\t : STRING[15]; //IP address of the Koyo PLC
END_VAR

VAR_OUTPUT
    q_xNoPLCResponse : BOOL := TRUE; //Could not reach the PLC if true
    q_anPLCResponse   : ARRAY [0..20] OF BYTE; //Buffer of coils retrieved from the other PLC
    q_xError         : BOOL := FALSE; //Transaction or other error
END_VAR
"""

NEW_INPUTS = """
VAR_IN_OUT
    //Complete command and status interface (see ST_XKoyoPLCModbus_Interface)
    iq_stKoyo : ST_XKoyoPLCModbus_Interface;
END_VAR
"""

text = replace_once(text, OLD_INPUTS, NEW_INPUTS, "koyo inputs")

OLD_HEAD = (
    "FUNCTION_BLOCK FB_XKoyoPLCModbus\n"
)
NEW_HEAD = """FUNCTION_BLOCK FB_XKoyoPLCModbus
(*
    Polls the input coils of a Koyo PLC over Modbus TCP and exposes the coil
    image together with the link status.

    Usage:
        stKoyo : ST_XKoyoPLCModbus_Interface;
        fbKoyo : FB_XKoyoPLCModbus;
        ...
        stKoyo.i_sIPAddr    := '192.168.1.10';
        stKoyo.i_tRetryTime := T#10S;
        fbKoyo(iq_stKoyo := stKoyo);
        // Coil image and status are read back from the same struct:
        aCoils  := stKoyo.q_anPLCResponse;
        xNoResp := stKoyo.q_xNoPLCResponse;
        xError  := stKoyo.q_xError;

    Objectives:
        - One VAR_IN_OUT interface struct carries every command and status
          field, so the block exposes no separate VAR_INPUT/VAR_OUTPUT
          terminals and can gain new fields without touching every call site.
        - Polling is retried every i_tRetryTime and each modbus transaction is
          bounded by a finite timeout (T#10S).

    History:
        2015-07-22  A. Wallace - original block
        2026-12-01  Interface refactor: the i_tRetryTime/i_sIPAddr inputs and the
                    q_xNoPLCResponse/q_anPLCResponse/q_xError outputs were
                    replaced by the single ST_XKoyoPLCModbus_Interface struct,
                    used as the sole command/status VAR_IN_OUT interface.
*)
"""
text = replace_once(text, OLD_HEAD, NEW_HEAD, "koyo header")

# ------------------------------------------------------------ implementation
text = replace_once(
    text,
    "      <ST><![CDATA[(* Look ma' no wires! *)",
    "      <ST><![CDATA[//Guard against an unassigned interface reference before touching any member\n"
    "IF NOT __ISVALIDREF(iq_stKoyo) THEN\n"
    "    RETURN;\n"
    "END_IF\n"
    "\n"
    "(* Look ma' no wires! *)",
    "koyo guard",
)

text = replace_once(
    text,
    "tonRetry.PT := i_tRetryTime;",
    "tonRetry.PT := iq_stKoyo.i_tRetryTime;",
    "koyo retry time",
)

text = replace_once(
    text,
    "fbKoyo_PLCInputCoilsRx(sIPAddr:='i_sIPAddr'",
    "fbKoyo_PLCInputCoilsRx(sIPAddr:=iq_stKoyo.i_sIPAddr",
    "koyo ip address",
)

text = replace_once(
    text,
    "{analysis +41}\n    q_xError := TRUE;\n",
    "{analysis +41}\n    iq_stKoyo.q_xError := TRUE;\n",
    "koyo error true (modbus)",
)

text = replace_once(
    text,
    "    q_xNoPLCResponse:= FALSE;\n    q_xError := FALSE;\n",
    "    iq_stKoyo.q_xNoPLCResponse:= FALSE;\n    iq_stKoyo.q_xError := FALSE;\n",
    "koyo response ok",
)

text = replace_once(
    text,
    "    q_xError := TRUE;\n    q_xNoPLCResponse:= TRUE;\n",
    "    iq_stKoyo.q_xError := TRUE;\n    iq_stKoyo.q_xNoPLCResponse:= TRUE;\n",
    "koyo no response",
)

text = replace_once(
    text,
    "q_anPLCResponse := anKoyo_PLC_CnBits;",
    "iq_stKoyo.q_anPLCResponse := anKoyo_PLC_CnBits;",
    "koyo coil image",
)

write(P, text)
print("FB_XKoyoPLCModbus rewritten")
