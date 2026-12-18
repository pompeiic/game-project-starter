#pragma once

#include "CoreMinimal.h"

/** Text that goes into a report (message, log tail, log ring, provider text files) is scrubbed of who and where first. Pure. */
namespace PlaytestPrivacy
{
	/**
	 * Replaces <drive>:\Users\<anyone>\ (either slash) and /home/<anyone>/ and /Users/<anyone>/ with a <user> folder, e-mail
	 * addresses with <email>, IPv4 addresses with <ip>, URL options that identify people (?Password=, ?Name=, ...) with
	 * ?<Key>=<removed>, and this machine's user name and computer name (case-insensitive) with <user> / <machine>.
	 */
	PLAYTESTFEEDBACK_API FString ScrubText(const FString& Text);

	/** ScrubText with given names (tests). Names shorter than 3 characters are left alone (they would eat ordinary words). */
	PLAYTESTFEEDBACK_API FString ScrubTextWith(const FString& Text, const FString& UserName, const FString& MachineName);

	/**
	 * Travel / match options ("Map?Key=Value?Flag...") without the options that identify people: Name, PlayerName, Password,
	 * PlayerId, UserId, Slots, Lobby, LobbyId, Token, Ticket, Auth, Email (case-insensitive keys). Everything else is kept in
	 * order, including the part before the first '?'.
	 */
	PLAYTESTFEEDBACK_API FString StripPersonalOptions(const FString& Options);
}
