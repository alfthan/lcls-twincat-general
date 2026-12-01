"""One-off refactor helper for task #689 (device FB interface structs).

Rewrites the three device/communication POUs so that their command and status
data live in a single VAR_IN_OUT interface struct.  Run once, then delete.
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


def replace_implementation(text, new_body, label):
    head = "<Implementation>\n      <ST><![CDATA["
    tail = "]]></ST>\n    </Implementation>"
    start = text.index(head) + len(head)
    end = text.index(tail)
    assert start <= end, label
    return text[:start] + new_body + text[end:]


# --------------------------------------------------------------- FB_ECATAutoRestart
P_ECAT = "LCLSGeneral/LCLSGeneral/POUs/Hardware/FB_ECATAutoRestart.TcPOU"

OLD_ECAT_DECL = """FUNCTION_BLOCK FB_ECATAutoRestart
VAR_INPUT
    sNetId          : T_AmsNetId;
    nSlaveAddr      : UINT;
    bEnable \t    : BOOL;
    nMaxErrorCount  : INT := 5; // Stop Trying to Change state after this many tries
END_VAR
VAR_IN_OUT
END_VAR
VAR_OUTPUT
    bError \t\t: BOOL;
    nErrorId\t: UDINT;
END_VAR
"""

NEW_ECAT_DECL = """FUNCTION_BLOCK FB_ECATAutoRestart
(*
    Supervises one EtherCAT slave: when the slave drops out of OP the block walks
    it back up the state sequence (BOOTSTRAP -> INIT -> PREOP -> SAFEOP -> OP) and,
    after a configurable number of failed attempts, stops trying and latches an
    error.

    Usage:
        stEcatAutoRestart : ST_ECATAutoRestart_Interface;
        fbEcatAutoRestart : FB_ECATAutoRestart;
        ...
        stEcatAutoRestart.sNetId     := '5.6.7.8.1.1';
        stEcatAutoRestart.nSlaveAddr := 1001;
        stEcatAutoRestart.bEnable    := TRUE;
        fbEcatAutoRestart(iq_stEcatAutoRestart := stEcatAutoRestart);
        // Read the status back from the same struct:
        xError   := stEcatAutoRestart.bError;
        nErrorId := stEcatAutoRestart.nErrorId;

    Objectives:
        - One VAR_IN_OUT interface struct carries every command and status field;
          the block exposes no separate VAR_INPUT/VAR_OUTPUT terminals.
        - Supervision is non-blocking: one ADS request at a time, each bounded by
          a finite timeout (T#5s on the state request).
        - Faults stay latched and clear only once the block is returned to its
          idle state with bEnable dropped.

    History:
        2026-12-01  Interface refactor: the sNetId/nSlaveAddr/bEnable/
                    nMaxErrorCount inputs and the bError/nErrorId outputs were
                    replaced by the single VAR_IN_OUT interface struct.
*)
VAR_IN_OUT
    // Complete command and status interface (see ST_ECATAutoRestart_Interface)
    iq_stEcatAutoRestart: ST_ECATAutoRestart_Interface;
END_VAR
"""

NEW_ECAT_IMPL = """
// Guard against an unassigned interface reference before touching any member
IF NOT __ISVALIDREF(iq_stEcatAutoRestart) THEN
    RETURN;
END_IF

StateMachine(bEnable:=iq_stEcatAutoRestart.bEnable,
    nMaxErrorCount := iq_stEcatAutoRestart.nMaxErrorCount,
    bfbGetBusy := fbgetSlaveState.bBusy,
    bfbGetUpdatedState => fbgetSlaveState.bExecute,
    bfbGetError := fbgetSlaveState.bError,
    nCurretState := fbgetSlaveState.state.deviceState,
    nNextState => fbsetSlaveState.reqState,
    sLogMessage=> sLogMessage,
    bLog=> bLog,
    bSetNextState=> fbsetSlaveState.bExecute,
    bfbSetBusy := fbsetSlaveState.bBusy,
    bfbSetError := fbsetSlaveState.bError,
    bError => iq_stEcatAutoRestart.bError);

fbgetSlaveState(sNetId:= iq_stEcatAutoRestart.sNetId, nSlaveAddr:= iq_stEcatAutoRestart.nSlaveAddr);
fbsetSlaveState(sNetId:= iq_stEcatAutoRestart.sNetId, nSlaveAddr:= iq_stEcatAutoRestart.nSlaveAddr, tTimeout:=T#5s);

IF bLog THEN
    fbLogger(sMsg:=sLogMessage, eSevr:=TcEventSeverity.Info);
END_IF

IF iq_stEcatAutoRestart.bError OR bStopTrying THEN
    iq_stEcatAutoRestart.bError := TRUE;
    IF fbgetSlaveState.bError OR bStopTrying THEN
           iq_stEcatAutoRestart.nErrorId := fbgetSlaveState.nErrId;
    ELSIF fbsetSlaveState.bError OR bStopTrying THEN
        iq_stEcatAutoRestart.nErrorId := fbsetSlaveState.nErrId;
    END_IF
ELSE
    iq_stEcatAutoRestart.bError := FALSE;
    iq_stEcatAutoRestart.nErrorId := 0 ;
END_IF

"""

OLD_ECAT_METHOD_DECL = """METHOD StateMachine
VAR_INPUT
    bEnable                 : BOOL;
    nCurretState            : WORD;
"""

NEW_ECAT_METHOD_DECL = """METHOD StateMachine
VAR_INPUT
    bEnable                 : BOOL;
    nCurretState            : WORD;
    // Failed state-change attempts allowed before the block stops trying
    nMaxErrorCount          : INT;
"""

text = read(P_ECAT)
text = replace_once(text, OLD_ECAT_DECL, NEW_ECAT_DECL, "ecat declaration")
text = replace_implementation(text, NEW_ECAT_IMPL, "ecat implementation")
text = replace_once(text, OLD_ECAT_METHOD_DECL, NEW_ECAT_METHOD_DECL, "ecat method decl")
write(P_ECAT, text)

print("FB_ECATAutoRestart rewritten")
