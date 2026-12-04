Scriptname A1ALMMGEF_KillStreakEffect extends ActiveMagicEffect
{CLM 2.2 Killin' Spree (weapon) and Streakin' (armour). Each kill within StreakSeconds of the last moves the wearer
or wielder one ability up StreakAbilities (one at a time; the last is the top). StreakSeconds without a kill ends
the streak.}

Spell[] Property StreakAbilities          const auto mandatory
float   Property StreakSeconds   = 15.0   const auto
int              TimerID         = 1      const
Actor Owner
int   Streak = 0

Event OnEffectStart(Actor akTarget, Actor akCaster)
	Owner = akTarget
	RegisterForRemoteEvent(akTarget, "OnKill")
	Log("started")
EndEvent

Event OnEffectFinish(Actor akTarget, Actor akCaster)
	UnregisterForRemoteEvent(akTarget, "OnKill")
	CancelTimer(TimerID)
	EndStreak(akTarget)
EndEvent

Event Actor.OnKill(Actor akSender, Actor akVictim)
	if (Streak < StreakAbilities.Length)
		if (Streak > 0)
			akSender.RemoveSpell(StreakAbilities[Streak - 1])
		endif
		akSender.AddSpell(StreakAbilities[Streak], false)
		Streak += 1
	endif
	StartTimer(StreakSeconds, TimerID)            ; starting a running timer restarts it
	Log("killed " + akVictim + ": streak " + Streak)
EndEvent

Event OnTimer(int aiTimerID)
	if (aiTimerID == TimerID)
		Actor who = GetTargetActor()
		if (!who)
			who = Owner
		endif
		EndStreak(who)
		Log("streak over")
	endif
EndEvent

Function EndStreak(Actor akWho)
	if (akWho && Streak > 0)
		akWho.RemoveSpell(StreakAbilities[Streak - 1])
	endif
	Streak = 0
EndFunction

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", GetBaseObject() + " on " + GetTargetActor() + ": " + asText)
EndFunction
