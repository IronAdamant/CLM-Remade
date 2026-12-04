Scriptname A1ALMMGEF_ExplodeOnDeathEffect extends ActiveMagicEffect
{CLM 2.2 Party Poppin': on a target that was hit. If it dies while the effect lasts (or the hit killed it), Blast
goes off where it fell, once per corpse: DoneFlag (an actor value of CLM's own, 0 by default) is set (not 0) on the body.
The enchantment has no conditions, so every hit starts a new instance; each looks for the death in four ways (already
dead at the start, the dying event, a check every half second, dead at the end), and the flag keeps it to one pop.
Optional sky burst (round 2, 2026-12-04: the rocket alone never burst): BurstDelay seconds after Blast, Burst goes off
BurstHeight units above the body, placed through a Marker (an XMarker) that is deleted afterwards.
Round 3 (2026-12-04): the launch's explosion force did not move the body, so with Lift set the body gets an upward
Havok impulse LiftDelay seconds after the launch (time for the corpse to go limp); DoneFlag holds a random ticket
instead of 1, so two instances that find the body at the same moment cannot both pop it.}

Explosion  Property Blast            const auto mandatory
ActorValue Property DoneFlag         const auto
Explosion  Property Burst            const auto
Form       Property Marker           const auto
float      Property BurstHeight = 1200.0 const auto
float      Property BurstDelay  = 1.2    const auto
float      Property Lift        = 0.0    const auto
float      Property LiftDelay   = 0.2    const auto
int                 TimerID = 1 const
Actor Victim
bool  Running = false

Event OnEffectStart(Actor akTarget, Actor akCaster)
	if (!akTarget)
		return
	endif
	Victim = akTarget
	if (akTarget.IsDead())
		Pop(akTarget, "dead at the start")
	else
		Running = true
		StartTimer(0.5, TimerID)
	endif
EndEvent

Event OnDying(Actor akKiller)
	Pop(Victim, "dying event")
EndEvent

Event OnTimer(int aiTimerID)
	if (aiTimerID == TimerID && Running && Victim)
		if (Victim.IsDead())
			Pop(Victim, "timer check")
		else
			StartTimer(0.5, TimerID)
		endif
	endif
EndEvent

Event OnEffectFinish(Actor akTarget, Actor akCaster)
	Running = false
	CancelTimer(TimerID)
	if (akTarget && akTarget.IsDead())
		Pop(akTarget, "dead at the end")
	endif
EndEvent

Function Pop(Actor akWho, string asPath)
	if (!akWho)
		return
	endif
	Running = false
	if (DoneFlag)
		if (akWho.GetValue(DoneFlag) != 0.0)
			Log(asPath + ": already popped")
			return
		endif
		; two instances can both read 0 at the same moment (round 2: one corpse popped twice), so each writes a
		; ticket of its own and only the one whose ticket is still there a moment later pops
		float ticket = Utility.RandomInt(1, 1000000) as float
		akWho.SetValue(DoneFlag, ticket)
		Utility.Wait(0.1)
		if (akWho.GetValue(DoneFlag) != ticket)
			Log(asPath + ": another instance popped")
			return
		endif
	endif
	ObjectReference made = akWho.PlaceAtMe(Blast)
	Log(asPath + ": popped, placed " + made + " (" + Blast + ") at " + akWho)
	if (Lift > 0.0)
		Utility.Wait(LiftDelay)
		akWho.ApplyHavokImpulse(0.0, 0.0, 1.0, Lift)
		Log("body thrown up, impulse " + Lift)
	endif
	if (Burst && Marker)
		ObjectReference sky = akWho.PlaceAtMe(Marker)
		sky.MoveTo(akWho, 0.0, 0.0, BurstHeight)
		Utility.Wait(BurstDelay)
		ObjectReference boom = sky.PlaceAtMe(Burst)
		Log("sky burst " + boom + " (" + Burst + ") " + BurstHeight + " units above " + akWho)
		sky.Delete()
	endif
EndFunction

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", GetBaseObject() + " on " + GetTargetActor() + ": " + asText)
EndFunction
