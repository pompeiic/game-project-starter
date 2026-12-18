#pragma once

#include "CoreMinimal.h"
#include "PlaytestFeedbackTypes.h"

class FJsonObject;
class FJsonValue;

/**
 * The report format "playtest-feedback/1": one zip per report with report.json, the screenshots, the scrubbed log tail,
 * the log ring and the game's attachments, at <dir>/<yyyyMMdd-HHmmss>_<id8>.zip with a copy of screenshot.png beside it.
 * Everything here is pure or file-only and safe on any thread unless noted.
 */
namespace PlaytestReport
{
	/** report.json "schema". */
	inline constexpr const TCHAR* Schema = TEXT("playtest-feedback/1");

	// --- Zip (own minimal writer and reader: works in Shipping, no Developer modules) ---------------------------------

	/** CRC-32 (IEEE 802.3, as zip / PNG), own table. Pass the previous result as Crc to continue. */
	PLAYTESTFEEDBACK_API uint32 Crc32(const uint8* Data, int64 Num, uint32 Crc = 0);

	/** Raw deflate (RFC 1951, no zlib header or trailer), as zip method 8 stores it. */
	PLAYTESTFEEDBACK_API bool DeflateRaw(const uint8* Data, int64 Num, TArray<uint8>& Out);
	/** Inflates raw deflate data of a known size. */
	PLAYTESTFEEDBACK_API bool InflateRaw(const uint8* Data, int64 Num, int64 UncompressedSize, TArray<uint8>& Out);

	struct FZipEntry
	{
		/** Path inside the zip ('/' separators). */
		FString Name;
		TArray<uint8> Data;
		/** Deflate (text) or store (already compressed: png and similar). */
		bool bDeflate = false;
	};

	/**
	 * A zip (local headers, data, central directory, end record; no zip64, so each entry and the whole file stay under
	 * 4 GB), names in UTF-8 (flag bit 11), DOS time = ModifiedLocal. A deflated entry that doesn't shrink is stored instead.
	 */
	PLAYTESTFEEDBACK_API bool WriteZip(const TArray<FZipEntry>& Entries, TArray<uint8>& OutZip, const FDateTime& ModifiedLocal = FDateTime::Now());

	struct FZipReadEntry
	{
		FString Name;
		/** 0 stored, 8 deflated. */
		uint16 Method = 0;
		uint32 Crc = 0;
		uint32 CompressedSize = 0;
		uint32 Size = 0;
		uint32 LocalHeaderOffset = 0;
		/** The uncompressed bytes (CRC checked). */
		TArray<uint8> Data;
	};

	/** Reads a zip from its central directory (stored and deflated entries; checks signatures, sizes and every CRC). */
	PLAYTESTFEEDBACK_API bool ReadZip(const TArray<uint8>& Zip, TArray<FZipReadEntry>& OutEntries, FString& OutError);

	// --- Report rules ----------------------------------------------------------------------------------------------------

	/**
	 * The lower-cased id when it matches one of Allowed (case-insensitive, spaces trimmed) or one of Extra, else Fallback.
	 * Categories use Fallback "other" and Extra {"bookmark"}; severities use Fallback "note".
	 */
	PLAYTESTFEEDBACK_API FString NormalizeId(const FString& Value, TConstArrayView<FName> Allowed, const TCHAR* Fallback, TConstArrayView<const TCHAR*> Extra = {});
	PLAYTESTFEEDBACK_API FString NormalizeCategory(const FString& Category, TConstArrayView<FName> AllowedCategories);
	PLAYTESTFEEDBACK_API FString NormalizeSeverity(const FString& Severity, TConstArrayView<FName> AllowedSeverities);
	/** At most MaxChars characters. */
	PLAYTESTFEEDBACK_API FString ClampMessage(const FString& Message, int32 MaxChars);
	/** The last MaxLines lines of Text (CRLF or LF), joined with '\n'. */
	PLAYTESTFEEDBACK_API FString TailLines(const FString& Text, int32 MaxLines);
	/**
	 * The last MaxLines lines of the file at Path, read with shared access (the log is open for writing), at most the last
	 * MaxBytes of it, scrubbed (PlaytestPrivacy::ScrubText). Empty if the file can't be read.
	 */
	PLAYTESTFEEDBACK_API FString ReadLogTail(const FString& Path, int32 MaxLines, int64 MaxBytes = 4 * 1024 * 1024);
	/** The log file this process writes, or empty. */
	PLAYTESTFEEDBACK_API FString CurrentLogPath();

	/** "<yyyyMMdd-HHmmss>_<first 8 hex of Id>" (local time). */
	PLAYTESTFEEDBACK_API FString ReportFileStem(const FDateTime& Local, const FString& Id);
	/**
	 * Where reports go: the absolute -PlaytestFeedbackDir=<dir> from the command line when present, else
	 * <ProjectSavedDir>/<Subdir>. Always a full path.
	 */
	PLAYTESTFEEDBACK_API FString ResolveReportDir(const FString& Subdir);
	/** Deletes the oldest *.zip in Dir (by name = time stamp) beyond Keep, with the .png of the same stem. Returns how many went. */
	PLAYTESTFEEDBACK_API int32 PruneReports(const FString& Dir, int32 Keep);

	/** Header fields of report.json, filled on the game thread. */
	struct FReportHeader
	{
		FString Id;
		FDateTime CreatedUtc;
		FString Category;
		FString Severity;
		TArray<FString> Tags;
		FString Message;
		EPlaytestFeedbackSource Source = EPlaytestFeedbackSource::Hotkey;
		FString InstallId;
		FString SessionId;
		/** privacy.consent_version: 0 = local only, nothing was uploaded or agreed to. Uploaders set their own. */
		int32 ConsentVersion = 0;
	};

	/** Rules BuildReportJson applies (from the settings). */
	struct FReportRules
	{
		TArray<FName> Categories;
		TArray<FName> Severities;
		int32 MaxMessageChars = 4000;
	};

	/**
	 * report.json without "attachments" (WriteReport adds it once the files exist): schema, id, created_utc, category,
	 * severity, tags, message (normalized, clamped, scrubbed), source, build, install_id, session_id, platform, state,
	 * perf, inputs, privacy. Null objects are left out, except state, which is always an object; every string in state
	 * goes through PlaytestPrivacy::ScrubText.
	 */
	PLAYTESTFEEDBACK_API TSharedRef<FJsonObject> BuildReportJson(const FReportHeader& Header, const FReportRules& Rules,
		TSharedPtr<FJsonObject> State, TSharedPtr<FJsonObject> Platform, TSharedPtr<FJsonObject> Perf,
		const TArray<TSharedPtr<FJsonValue>>* Inputs);

	/** Compact JSON text. */
	PLAYTESTFEEDBACK_API FString ToJsonString(const TSharedRef<FJsonObject>& Object);

	/** Everything the worker needs to write one report (collected on the game thread). */
	struct FReportJob
	{
		FString Id;
		/** Compact report.json text without "attachments" (an object: ends with '}'). */
		FString ReportJson;
		/** Read and scrubbed on the worker; empty = no log.txt. */
		FString LogPath;
		int32 LogTailLines = 1500;
		/** The log ring text (scrubbed on the worker); empty = no recent.log. */
		FString RecentLog;
		/** Raw frames (PNG-encoded on the worker); empty = none. */
		TArray<FColor> ShotPixels;
		FIntPoint ShotSize = FIntPoint::ZeroValue;
		TArray<FColor> CleanPixels;
		FIntPoint CleanSize = FIntPoint::ZeroValue;
		/** Game files (names validated by FPlaytestContext). */
		TArray<FPlaytestAttachment> Attachments;
		/** Output: <Dir>/<Stem>.zip and <Dir>/<Stem>.png. */
		FString Dir;
		FString Stem;
		int32 MaxLocalReports = 50;
	};

	/** Writes <Stem>.zip.tmp, renames it to <Stem>.zip, writes the PNG copy, then prunes old reports. Any thread. */
	PLAYTESTFEEDBACK_API FPlaytestReportResult WriteReport(FReportJob&& Job);
}
