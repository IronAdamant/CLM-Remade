Scriptname A1ALMMGEF_CrowdEffect extends ActiveMagicEffect
{CLM 2.2 Outnumbered: on the wielder. Every Interval seconds in combat it counts the living actors hostile to them
within Radius and gives the ability for that many (Tiers[0] for one ... the last for that many or more).}

Spell[]   Property Tiers                const auto mandatory
Keyword[] Property ActorTypes           const auto mandatory
float     Property Radius     = 1050.0  const auto
float     Property Interval   = 2.0     const auto
int                TimerID    = 1       const
Actor Owner
int   Current = 0

Event OnEffectStart(Actor akTarget, Actor akCaster)
	Owner = akTarget
	StartTimer(Interval, TimerID)
EndEvent

Event OnEffectFinish(Actor akTarget, Actor akCaster)
	CancelTimer(TimerID)
	Owner = None
	if (Current > 0)
		akTarget.RemoveSpell(Tiers[Current - 1])
		Current = 0
	endif
EndEvent

Event OnTimer(int aiTimerID)
	if (aiTimerID != TimerID || !Owner)
		return
	endif
	int count = 0
	if (Owner.IsInCombat())
		Actor[] seen = new Actor[0]
		int k = 0
		while (k < ActorTypes.Length && count < Tiers.Length)
			ObjectReference[] near = Owner.FindAllReferencesWithKeyword(ActorTypes[k], Radius)
			int i = 0
			while (i < near.Length && count < Tiers.Length)
				Actor a = near[i] as Actor
				if (a && a != Owner && seen.Find(a) < 0 && !a.IsDead() && a.IsHostileToActor(Owner))
					seen.Add(a)
					count += 1
				endif
				i += 1
			endwhile
			k += 1
		endwhile
	endif
	if (Owner && count != Current)
		if (Current > 0)
			Owner.RemoveSpell(Tiers[Current - 1])
		endif
		if (count > 0)
			Owner.AddSpell(Tiers[count - 1], false)
		endif
		Log(count + " hostiles near (was " + Current + ")")
		Current = count
	endif
	if (Owner)
		StartTimer(Interval, TimerID)
	endif
EndEvent

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", GetBaseObject() + " on " + GetTargetActor() + ": " + asText)
EndFunction
