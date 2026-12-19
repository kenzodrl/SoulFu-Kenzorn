extends Node

const NICEWARE_PHRASE := "I SWEAR I DID SOMETHING NICE"
var niceware_unlocked: bool = false

func try_unlock(phrase: String) -> bool:
	if phrase.strip_edges().to_upper() == NICEWARE_PHRASE:
		niceware_unlocked = true
		return true
	return false
