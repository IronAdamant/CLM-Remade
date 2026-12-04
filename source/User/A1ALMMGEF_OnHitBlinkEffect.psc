Scriptname A1ALMMGEF_OnHitBlinkEffect extends ActiveMagicEffect
{CLM 2.2 Panic Button. When the wearer is hit at or below LowHealthPercentage health, they are moved Distance
straight away from the attacker and SelfSpell (optional) is cast on them; then it waits Cooldown seconds. Outdoors
only: indoors the move could put them inside a wall. Runs from a perk's ability, so several pieces still give one
effect.}

ActorValue Property Health                         const auto mandatory
float      Property Distance             = 700.0   const auto
Spell      Property SelfSpell                      const auto
float      Property LowHealthPercentage  = 0.2     const auto
float      Property Cooldown             = 120.0   const auto
int                 TimerID              = 1       const
bool                OnCooldown           = false

Event OnEffectStart(Actor akTarget, Actor akCaster)
	RegisterForHitEvent(akTarget)
	Log("started")
EndEvent

Event OnHit(ObjectReference akTarget, ObjectReference akAggressor, Form akSource, Projectile akProjectile, bool abPowerAttack, bool abSneakAttack, bool abBashAttack, bool abHitBlocked, string apMaterial)
	Actor wearer = akTarget as Actor
	if (!OnCooldown && wearer && akAggressor && akAggressor != akTarget && wearer.GetValuePercentage(Health) <= LowHealthPercentage && !wearer.IsInInterior())
		float dx = wearer.GetPositionX() - akAggressor.GetPositionX()
		float dy = wearer.GetPositionY() - akAggressor.GetPositionY()
		float span = Math.sqrt(dx * dx + dy * dy)
		if (span >= 1.0)
			OnCooldown = true
			StartTimer(Cooldown, TimerID)
			wearer.MoveTo(wearer, dx / span * Distance, dy / span * Distance, 60.0)
			if (SelfSpell)
				SelfSpell.Cast(wearer, wearer)
			endif
			Log("hit by " + akAggressor + ": blinked " + Distance + " away")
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
