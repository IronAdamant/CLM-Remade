Scriptname A1ALMMGEF_AdaptEffect extends ActiveMagicEffect
{CLM 2.2 Adaptin': on the wearer. A hit gives the resistance ability that matches the weapon that hit them, for
Seconds: Abilities[i] where the weapon has Types[i], else the last of Abilities (one more than Types: ballistic).
One ability at a time; another hit of the same kind restarts the time.}

Keyword[] Property Types            const auto mandatory
Spell[]   Property Abilities        const auto mandatory
float     Property Seconds  = 10.0  const auto
int                TimerID  = 1     const
Actor Owner
Spell Current

Event OnEffectStart(Actor akTarget, Actor akCaster)
	Owner = akTarget
	RegisterForHitEvent(akTarget)
EndEvent

Event OnEffectFinish(Actor akTarget, Actor akCaster)
	CancelTimer(TimerID)
	if (Current)
		akTarget.RemoveSpell(Current)
		Current = None
	endif
EndEvent

Event OnHit(ObjectReference akTarget, ObjectReference akAggressor, Form akSource, Projectile akProjectile, bool abPowerAttack, bool abSneakAttack, bool abBashAttack, bool abHitBlocked, string apMaterial)
	Actor wearer = akTarget as Actor
	if (wearer && akAggressor != akTarget)
		Spell pick = Abilities[Abilities.Length - 1]
		int i = 0
		while (akSource && i < Types.Length)
			if (akSource.HasKeyword(Types[i]))
				pick = Abilities[i]
				i = Types.Length
			endif
			i += 1
		endwhile
		if (pick != Current)
			if (Current)
				wearer.RemoveSpell(Current)
			endif
			wearer.AddSpell(pick, false)
			Current = pick
			Log("hit with " + akSource + ": adapts with " + pick)
		endif
		StartTimer(Seconds, TimerID)
	endif
	RegisterForHitEvent(akTarget)
EndEvent

Event OnTimer(int aiTimerID)
	if (aiTimerID == TimerID && Current)
		Actor who = GetTargetActor()
		if (!who)
			who = Owner
		endif
		if (who)
			who.RemoveSpell(Current)
		endif
		Current = None
	endif
EndEvent

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", GetBaseObject() + " on " + GetTargetActor() + ": " + asText)
EndFunction
