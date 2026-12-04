Scriptname A1ALMMGEF_OnBlockEffect extends ActiveMagicEffect
{CLM 2.2 Parryin' and Inspirin' Defence (Xiroim's requests). A copy of A1ALMMGEF_OnMeleeEffect that reacts only to
melee or unarmed hits the wearer BLOCKED. With a ChanceToCast roll and a Cooldown in seconds (0 = none):
casts SpellToCast (optional) on the attacker, and adds SelfAbility (optional) to the wearer for AbilitySeconds;
another block restarts that time instead of adding to it. An ability, because a timed spell cast on oneself did not
change speed in game (2.1 testing).}

Keyword Property WeaponTypeHandtoHand         const auto mandatory
Keyword Property WeaponTypeUnarmed            const auto mandatory
Keyword Property WeaponTypeMelee1H            const auto mandatory
Keyword Property WeaponTypeMelee2H            const auto mandatory
Spell   Property SpellToCast                  const auto
float   Property ChanceToCast         = 1.0   const auto
float   Property Cooldown             = 0.0   const auto
Spell   Property SelfAbility                  const auto
float   Property AbilitySeconds       = 15.0  const auto
int              TimerID              = 1     const
int              AbilityTimerID       = 2     const
bool             OnCooldown           = false
Actor            Owner

Event OnEffectStart(Actor akTarget, Actor akCaster)
	Owner = akTarget
	RegisterForHitEvent(akTarget)
	Log("started")
EndEvent

Event OnEffectFinish(Actor akTarget, Actor akCaster)
	if (SelfAbility)
		CancelTimer(AbilityTimerID)
		akTarget.RemoveSpell(SelfAbility)
	endif
EndEvent

Event OnHit(ObjectReference akTarget, ObjectReference akAggressor, Form akSource, Projectile akProjectile, bool abPowerAttack, bool abSneakAttack, bool abBashAttack, bool abHitBlocked, string apMaterial)
	bool melee = akSource && (akSource.HasKeyword(WeaponTypeHandtoHand) || akSource.HasKeyword(WeaponTypeUnarmed) || akSource.HasKeyword(WeaponTypeMelee1H) || akSource.HasKeyword(WeaponTypeMelee2H))
	Log("hit by " + akAggressor + " with " + akSource + ": melee " + melee + ", blocked " + abHitBlocked + ", power " + abPowerAttack + ", bash " + abBashAttack)
	if (!OnCooldown && melee && abHitBlocked && ChanceToCast >= Utility.RandomFloat(0.0, 1.0))
		Actor wearer = akTarget as Actor
		Actor attacker = akAggressor as Actor
		if (SpellToCast && wearer && attacker && !attacker.IsDead())
			SpellToCast.Cast(wearer, attacker)
		endif
		if (SelfAbility && wearer)
			wearer.AddSpell(SelfAbility, false)
			StartTimer(AbilitySeconds, AbilityTimerID)      ; starting a running timer restarts it
		endif
		Log("parried: cast " + SpellToCast + ", ability " + SelfAbility)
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
	elseif (aiTimerID == AbilityTimerID && SelfAbility)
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
