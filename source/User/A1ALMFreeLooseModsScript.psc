Scriptname A1ALMFreeLooseModsScript extends Quest
{CLM 2.2, PC/Xbox: while Free crafting is on, a CLM legendary's loose mod that lands in the player's inventory
(the workbench hands one back when a legendary is swapped off a weapon or armour) is taken away at once, so free
legendaries cannot be turned into loose mods to sell or keep. Free crafting is on when the setting item is carried
or (F4SE menu) its global is 1. Loose mods the player already had are left alone, and nothing is removed in Costly
or Loot mode. Generated with its form list by tools/config/free_loose.py.}

FormList       Property LooseMods  const auto mandatory
{every CLM legendary's loose mod}
MiscObject     Property FreeItem   const auto mandatory
{CLM Setting: Free crafting}
GlobalVariable Property FreeGlobal const auto mandatory
{the same setting from the F4SE menu}

Event OnInit()
	Watch()
EndEvent

Event Actor.OnPlayerLoadGame(Actor akSender)
	Watch()
EndEvent

Function Watch()
	Actor player = Game.GetPlayer()
	RemoveAllInventoryEventFilters()
	AddInventoryEventFilter(LooseMods)
	RegisterForRemoteEvent(player, "OnItemAdded")
	RegisterForRemoteEvent(player, "OnPlayerLoadGame")
EndFunction

Event ObjectReference.OnItemAdded(ObjectReference akSender, Form akBaseItem, int aiItemCount, ObjectReference akItemReference, ObjectReference akSourceContainer)
	if (akSender.GetItemCount(FreeItem) > 0 || FreeGlobal.GetValue() == 1.0)
		akSender.RemoveItem(akBaseItem, aiItemCount, true)
		Log("Free crafting: removed " + aiItemCount + " x " + akBaseItem)
	endif
EndEvent

; testing traces for the debug recorder (debug/build_recorder.py); release builds strip them with their calls
Function Log(string asText) DebugOnly
	Debug.TraceUser("CLM", "Free crafting loose mods: " + asText)
EndFunction
