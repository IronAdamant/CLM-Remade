Scriptname A1ALMMGEF_OnHitFromBehindEffect extends ActiveMagicEffect
{CLM 2.2 Better Part of Valour. When the wearer, at or below LowHealthPercentage health, is hit by someone outside
the 180 degrees they are facing (from behind or the side), SelfAbility is added to them for AbilitySeconds; then it
waits Cooldown seconds. Runs from a perk's ability, so several pieces still give one effect.}

ActorValue Property Health                         const auto mandatory
Spell      Property SelfAbility                    const auto mandatory
float      Property AbilitySeconds       = 6.0     const auto
float      Property LowHealthPercentage  = 0.3     const auto
float      Property Cooldown             = 6.0     const auto
int                 TimerID              = 1       const
int                 AbilityTimerID       = 2       const
bool                OnCooldown           = false
Actor               Owner

Event OnEffectStart(Actor akTarget, Actor akCaster)
	Owner = akTarget
	RegisterForHitEvent(akTarget)
	Log("started")
EndEvent

Event OnEffectFinish(Actor akTarget, Actor akCaster)
	CancelTimer(AbilityTimerID)
	akTarget.RemoveSpell(SelfAbility)
EndEvent

Event OnHit(ObjectReference akTarget, ObjectReference akAggressor, Form akSource, Projectile akProjectile, bool abPowerAttack, bool abSneakAttack, bool abBashAttack, bool abHitBlocked, string apMaterial)
	Actor wearer = akTarget as Actor
	if (!OnCooldown && wearer && akAggressor && akAggressor != akTarget && wearer.GetValuePercentage(Health) <= LowHealthPercentage)
		float angle = wearer.GetHeadingAngle(akAggressor)
		if (Math.abs(angle) > 90.0)
			wearer.AddSpell(SelfAbility, false)
			StartTimer(AbilitySeconds, AbilityTimerID)
			OnCooldown = true
			StartTimer(Cooldown, TimerID)
			Log("hit by " + akAggressor + " from " + angle + " degrees: " + SelfAbility + " for " + AbilitySeconds + " s")
		endif
	endif
	RegisterForHitEvent(akTarget)
EndEvent

Event OnTimer(int aiTimerID)
	if (aiTimerID == TimerID)
		OnCooldown = false
	elseif (aiTimerID == AbilityTimerID)
		Actor who = GetTargetActor()
		if (!who)
			who = Owner
		endif
		if (who)
			who.RemoveSpell(SelfAbility)
		endif
	endif
EndEvent

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", GetBaseObject() + " on " + GetTargetActor() + ": " + asText)
EndFunction
