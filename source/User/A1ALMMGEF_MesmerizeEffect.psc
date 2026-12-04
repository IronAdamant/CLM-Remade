Scriptname A1ALMMGEF_MesmerizeEffect extends ActiveMagicEffect
{CLM 2.2 Mesmerizin': a timed script effect on a hit human, which keeps it out of the fight while the effect lasts.
Its Aggression is brought down to 0 (will not start a fight), and every Interval seconds its combat is stopped again,
also after the wielder hits it again. At the end its Aggression goes back up by what was taken (ModValue, so two
overlapping effects cannot leave the actor changed). The effect's hit shader (pink) shows who is mesmerised.
Round 3 (2026-12-04) put this on a Calm effect, which never took hold (the script never started); round 4 is a plain
script effect.}

ActorValue Property Aggression const auto mandatory
float      Property Interval = 0.5 const auto
int                 TimerID = 1 const
Actor Victim
float Taken = 0.0

Event OnEffectStart(Actor akTarget, Actor akCaster)
	if (!akTarget)
		return
	endif
	Victim = akTarget
	Taken = akTarget.GetValue(Aggression)
	if (Taken > 0.0)
		akTarget.ModValue(Aggression, -Taken)
	endif
	akTarget.StopCombat()
	Log("mesmerised by " + akCaster + ": aggression " + Taken + " -> 0, in combat " + akTarget.IsInCombat())
	StartTimer(Interval, TimerID)
EndEvent

Event OnTimer(int aiTimerID)
	if (aiTimerID == TimerID && Victim && !Victim.IsDead())
		if (Victim.IsInCombat())
			Victim.StopCombat()
			Log("was fighting again: stopped")
		endif
		StartTimer(Interval, TimerID)
	endif
EndEvent

Event OnEffectFinish(Actor akTarget, Actor akCaster)
	CancelTimer(TimerID)
	if (Victim && Taken > 0.0)
		Victim.ModValue(Aggression, Taken)
	endif
	Log("daze over: aggression back up by " + Taken)
EndEvent

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", GetBaseObject() + " on " + GetTargetActor() + ": " + asText)
EndFunction
