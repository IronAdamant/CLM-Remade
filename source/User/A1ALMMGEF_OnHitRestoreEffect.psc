Scriptname A1ALMMGEF_OnHitRestoreEffect extends ActiveMagicEffect
{CLM 2.2 Pain-Fuelled. Every hit the wearer takes from someone else restores Amount of Value (Action Points), at
most once every Cooldown seconds. Runs from a perk's ability, so several pieces still give one effect.}

ActorValue Property Value              const auto mandatory
float      Property Amount   = 10.0    const auto
float      Property Cooldown = 1.0     const auto
int                 TimerID  = 1       const
bool                OnCooldown = false

Event OnEffectStart(Actor akTarget, Actor akCaster)
	RegisterForHitEvent(akTarget)
	Log("started")
EndEvent

Event OnHit(ObjectReference akTarget, ObjectReference akAggressor, Form akSource, Projectile akProjectile, bool abPowerAttack, bool abSneakAttack, bool abBashAttack, bool abHitBlocked, string apMaterial)
	Actor wearer = akTarget as Actor
	if (!OnCooldown && wearer && akAggressor != akTarget)
		wearer.RestoreValue(Value, Amount)
		Log("hit by " + akAggressor + ": restored " + Amount + " of " + Value)
		if (Cooldown > 0.0)
			OnCooldown = true
			StartTimer(Cooldown, TimerID)
		endif
	endif
	RegisterForHitEvent(akTarget)
EndEvent

Event OnTimer(int aiTimerID)
	if (aiTimerID == TimerID)
		OnCooldown = false
	endif
EndEvent

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", GetBaseObject() + " on " + GetTargetActor() + ": " + asText)
EndFunction
