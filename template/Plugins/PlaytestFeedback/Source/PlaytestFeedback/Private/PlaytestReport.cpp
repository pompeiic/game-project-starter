#include "PlaytestReport.h"
#include "PlaytestBuildStamp.h"
#include "PlaytestPrivacy.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformOutputDevices.h"
#include "ImageUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

THIRD_PARTY_INCLUDES_START
#include "zlib.h"
THIRD_PARTY_INCLUDES_END

// --- CRC-32 and deflate ---------------------------------------------------------------------------------------------------

namespace
{
	struct FPlaytestCrcTable
	{
		uint32 Values[256];
		FPlaytestCrcTable()
		{
			for (uint32 N = 0; N < 256; ++N)
			{
				uint32 C = N;
				for (int32 K = 0; K < 8; ++K)
				{
					C = (C & 1u) ? (0xEDB88320u ^ (C >> 1)) : (C >> 1);
				}
				Values[N] = C;
			}
		}
	};
}

uint32 PlaytestReport::Crc32(const uint8* Data, int64 Num, uint32 Crc)
{
	static const FPlaytestCrcTable Table;
	uint32 C = Crc ^ 0xFFFFFFFFu;
	for (int64 I = 0; I < Num; ++I)
	{
		C = Table.Values[(C ^ Data[I]) & 0xFFu] ^ (C >> 8);
	}
	return C ^ 0xFFFFFFFFu;
}

bool PlaytestReport::DeflateRaw(const uint8* Data, int64 Num, TArray<uint8>& Out)
{
	Out.Reset();
	if (Num < 0 || Num > MAX_int32)
	{
		return false;
	}
	z_stream Stream;
	FMemory::Memzero(Stream);
	// -15 window bits = raw deflate (no zlib header / Adler trailer), as zip method 8 wants it.
	if (deflateInit2(&Stream, Z_DEFAULT_COMPRESSION, Z_DEFLATED, -15, 8, Z_DEFAULT_STRATEGY) != Z_OK)
	{
		return false;
	}
	const uLong Bound = deflateBound(&Stream, (uLong)Num);
	Out.SetNumUninitialized((int32)FMath::Min<uint64>(Bound, (uint64)MAX_int32));
	Stream.next_in = const_cast<Bytef*>(Data);
	Stream.avail_in = (uInt)Num;
	Stream.next_out = Out.GetData();
	Stream.avail_out = (uInt)Out.Num();
	const int Result = deflate(&Stream, Z_FINISH);
	const uLong Written = Stream.total_out;
	deflateEnd(&Stream);
	if (Result != Z_STREAM_END)
	{
		Out.Reset();
		return false;
	}
	Out.SetNum((int32)Written);
	return true;
}

bool PlaytestReport::InflateRaw(const uint8* Data, int64 Num, int64 UncompressedSize, TArray<uint8>& Out)
{
	Out.Reset();
	if (Num < 0 || Num > MAX_int32 || UncompressedSize < 0 || UncompressedSize > MAX_int32)
	{
		return false;
	}
	z_stream Stream;
	FMemory::Memzero(Stream);
	if (inflateInit2(&Stream, -15) != Z_OK)
	{
		return false;
	}
	Out.SetNumUninitialized((int32)UncompressedSize);
	Stream.next_in = const_cast<Bytef*>(Data);
	Stream.avail_in = (uInt)Num;
	Stream.next_out = Out.GetData();
	Stream.avail_out = (uInt)Out.Num();
	const int Result = inflate(&Stream, Z_FINISH);
	const uLong Written = Stream.total_out;
	inflateEnd(&Stream);
	if (Result != Z_STREAM_END || (int64)Written != UncompressedSize)
	{
		Out.Reset();
		return false;
	}
	return true;
}

// --- Zip ------------------------------------------------------------------------------------------------------------------

namespace
{
	constexpr uint32 ZipLocalSig = 0x04034b50;
	constexpr uint32 ZipCentralSig = 0x02014b50;
	constexpr uint32 ZipEndSig = 0x06054b50;
	constexpr uint16 ZipUtf8Flag = 1 << 11;
	constexpr uint16 ZipVersion20 = 20;

	void ZipPut16(TArray<uint8>& Out, uint16 V)
	{
		Out.Add((uint8)(V & 0xFF));
		Out.Add((uint8)(V >> 8));
	}

	void ZipPut32(TArray<uint8>& Out, uint32 V)
	{
		ZipPut16(Out, (uint16)(V & 0xFFFF));
		ZipPut16(Out, (uint16)(V >> 16));
	}

	uint16 ZipGet16(const TArray<uint8>& In, int64 At)
	{
		return (uint16)(In[At] | (In[At + 1] << 8));
	}

	uint32 ZipGet32(const TArray<uint8>& In, int64 At)
	{
		return (uint32)ZipGet16(In, At) | ((uint32)ZipGet16(In, At + 2) << 16);
	}

	void ZipDosTime(const FDateTime& Local, uint16& OutTime, uint16& OutDate)
	{
		const int32 Year = FMath::Clamp(Local.GetYear(), 1980, 2107);
		OutTime = (uint16)((Local.GetHour() << 11) | (Local.GetMinute() << 5) | (Local.GetSecond() / 2));
		OutDate = (uint16)(((Year - 1980) << 9) | (Local.GetMonth() << 5) | Local.GetDay());
	}
}

bool PlaytestReport::WriteZip(const TArray<FZipEntry>& Entries, TArray<uint8>& OutZip, const FDateTime& ModifiedLocal)
{
	OutZip.Reset();
	uint16 Time = 0, Date = 0;
	ZipDosTime(ModifiedLocal, Time, Date);

	struct FCentral
	{
		TArray<uint8> Name;
		uint16 Method = 0;
		uint32 Crc = 0;
		uint32 CompressedSize = 0;
		uint32 Size = 0;
		uint32 Offset = 0;
	};
	if (Entries.Num() > 0xFFFF)
	{
		return false;
	}
	TArray<FCentral> Central;
	Central.Reserve(Entries.Num());

	for (const FZipEntry& Entry : Entries)
	{
		FTCHARToUTF8 Utf8(*Entry.Name);
		if (Utf8.Length() <= 0 || Utf8.Length() > 0xFFFF || (uint64)Entry.Data.Num() > 0xFFFFFFFEull)
		{
			return false;
		}
		FCentral C;
		C.Name.Append((const uint8*)Utf8.Get(), Utf8.Length());
		C.Crc = Crc32(Entry.Data.GetData(), Entry.Data.Num());
		C.Size = (uint32)Entry.Data.Num();

		TArray<uint8> Deflated;
		const bool bDeflated = Entry.bDeflate && Entry.Data.Num() > 0 && DeflateRaw(Entry.Data.GetData(), Entry.Data.Num(), Deflated)
			&& Deflated.Num() < Entry.Data.Num();
		const TArray<uint8>& Payload = bDeflated ? Deflated : Entry.Data;
		C.Method = bDeflated ? 8 : 0;
		C.CompressedSize = (uint32)Payload.Num();
		if ((uint64)OutZip.Num() > 0xFFFFFFFEull || (uint64)OutZip.Num() + 30 + C.Name.Num() + Payload.Num() > (uint64)MAX_int32)
		{
			return false;
		}
		C.Offset = (uint32)OutZip.Num();

		ZipPut32(OutZip, ZipLocalSig);
		ZipPut16(OutZip, ZipVersion20);
		ZipPut16(OutZip, ZipUtf8Flag);
		ZipPut16(OutZip, C.Method);
		ZipPut16(OutZip, Time);
		ZipPut16(OutZip, Date);
		ZipPut32(OutZip, C.Crc);
		ZipPut32(OutZip, C.CompressedSize);
		ZipPut32(OutZip, C.Size);
		ZipPut16(OutZip, (uint16)C.Name.Num());
		ZipPut16(OutZip, 0); // extra
		OutZip.Append(C.Name);
		OutZip.Append(Payload);
		Central.Add(MoveTemp(C));
	}

	const uint32 CentralStart = (uint32)OutZip.Num();
	for (const FCentral& C : Central)
	{
		ZipPut32(OutZip, ZipCentralSig);
		ZipPut16(OutZip, ZipVersion20); // made by: MS-DOS, 2.0
		ZipPut16(OutZip, ZipVersion20);
		ZipPut16(OutZip, ZipUtf8Flag);
		ZipPut16(OutZip, C.Method);
		ZipPut16(OutZip, Time);
		ZipPut16(OutZip, Date);
		ZipPut32(OutZip, C.Crc);
		ZipPut32(OutZip, C.CompressedSize);
		ZipPut32(OutZip, C.Size);
		ZipPut16(OutZip, (uint16)C.Name.Num());
		ZipPut16(OutZip, 0); // extra
		ZipPut16(OutZip, 0); // comment
		ZipPut16(OutZip, 0); // disk
		ZipPut16(OutZip, 0); // internal attributes
		ZipPut32(OutZip, 0); // external attributes
		ZipPut32(OutZip, C.Offset);
		OutZip.Append(C.Name);
	}
	const uint32 CentralSize = (uint32)OutZip.Num() - CentralStart;

	ZipPut32(OutZip, ZipEndSig);
	ZipPut16(OutZip, 0);
	ZipPut16(OutZip, 0);
	ZipPut16(OutZip, (uint16)Central.Num());
	ZipPut16(OutZip, (uint16)Central.Num());
	ZipPut32(OutZip, CentralSize);
	ZipPut32(OutZip, CentralStart);
	ZipPut16(OutZip, 0); // comment
	return true;
}

bool PlaytestReport::ReadZip(const TArray<uint8>& Zip, TArray<FZipReadEntry>& OutEntries, FString& OutError)
{
	OutEntries.Reset();
	const int64 Size = Zip.Num();
	if (Size < 22)
	{
		OutError = TEXT("too short for an end record");
		return false;
	}
	int64 End = INDEX_NONE;
	for (int64 At = Size - 22; At >= FMath::Max<int64>(0, Size - 22 - 0xFFFF); --At)
	{
		if (ZipGet32(Zip, At) == ZipEndSig && At + 22 + ZipGet16(Zip, At + 20) == Size)
		{
			End = At;
			break;
		}
	}
	if (End == INDEX_NONE)
	{
		OutError = TEXT("no end of central directory record");
		return false;
	}
	const int32 Count = ZipGet16(Zip, End + 10);
	const int64 CentralSize = ZipGet32(Zip, End + 12);
	const int64 CentralStart = ZipGet32(Zip, End + 16);
	if (ZipGet16(Zip, End + 8) != Count || CentralStart + CentralSize != End)
	{
		OutError = TEXT("central directory size / offset / count don't add up");
		return false;
	}

	int64 At = CentralStart;
	for (int32 I = 0; I < Count; ++I)
	{
		if (At + 46 > End || ZipGet32(Zip, At) != ZipCentralSig)
		{
			OutError = FString::Printf(TEXT("entry %d: bad central header"), I);
			return false;
		}
		FZipReadEntry E;
		E.Method = ZipGet16(Zip, At + 10);
		E.Crc = ZipGet32(Zip, At + 16);
		E.CompressedSize = ZipGet32(Zip, At + 20);
		E.Size = ZipGet32(Zip, At + 24);
		const int32 NameLen = ZipGet16(Zip, At + 28);
		const int32 ExtraLen = ZipGet16(Zip, At + 30);
		const int32 CommentLen = ZipGet16(Zip, At + 32);
		E.LocalHeaderOffset = ZipGet32(Zip, At + 42);
		if (At + 46 + NameLen > End)
		{
			OutError = FString::Printf(TEXT("entry %d: name past the directory"), I);
			return false;
		}
		E.Name = FString(FUTF8ToTCHAR((const ANSICHAR*)Zip.GetData() + At + 46, NameLen));
		At += 46 + NameLen + ExtraLen + CommentLen;

		const int64 Local = E.LocalHeaderOffset;
		if (Local + 30 > CentralStart || ZipGet32(Zip, Local) != ZipLocalSig || ZipGet16(Zip, Local + 26) != NameLen
			|| ZipGet16(Zip, Local + 8) != E.Method || ZipGet32(Zip, Local + 14) != E.Crc)
		{
			OutError = FString::Printf(TEXT("%s: local header doesn't match"), *E.Name);
			return false;
		}
		const int64 DataStart = Local + 30 + NameLen + ZipGet16(Zip, Local + 28);
		if (DataStart + E.CompressedSize > CentralStart)
		{
			OutError = FString::Printf(TEXT("%s: data past the central directory"), *E.Name);
			return false;
		}
		if (E.Method == 0)
		{
			if (E.CompressedSize != E.Size)
			{
				OutError = FString::Printf(TEXT("%s: stored sizes differ"), *E.Name);
				return false;
			}
			E.Data.Append(Zip.GetData() + DataStart, (int32)E.Size);
		}
		else if (E.Method == 8)
		{
			if (!InflateRaw(Zip.GetData() + DataStart, E.CompressedSize, E.Size, E.Data))
			{
				OutError = FString::Printf(TEXT("%s: inflate failed"), *E.Name);
				return false;
			}
		}
		else
		{
			OutError = FString::Printf(TEXT("%s: method %d not supported"), *E.Name, E.Method);
			return false;
		}
		if (Crc32(E.Data.GetData(), E.Data.Num()) != E.Crc)
		{
			OutError = FString::Printf(TEXT("%s: CRC mismatch"), *E.Name);
			return false;
		}
		OutEntries.Add(MoveTemp(E));
	}
	return true;
}

// --- Report rules ---------------------------------------------------------------------------------------------------------

FString PlaytestReport::NormalizeId(const FString& Value, TConstArrayView<FName> Allowed, const TCHAR* Fallback, TConstArrayView<const TCHAR*> Extra)
{
	const FString Lower = Value.TrimStartAndEnd().ToLower();
	if (!Lower.IsEmpty())
	{
		for (const FName& Id : Allowed)
		{
			if (!Id.IsNone() && Lower.Equals(Id.ToString(), ESearchCase::IgnoreCase))
			{
				return Lower;
			}
		}
		for (const TCHAR* Id : Extra)
		{
			if (Id && Lower.Equals(Id, ESearchCase::IgnoreCase))
			{
				return Lower;
			}
		}
	}
	return FString(Fallback);
}

FString PlaytestReport::NormalizeCategory(const FString& Category, TConstArrayView<FName> AllowedCategories)
{
	static const TCHAR* const Extra[] = { TEXT("bookmark"), TEXT("other") };
	return NormalizeId(Category, AllowedCategories, TEXT("other"), MakeArrayView(Extra));
}

FString PlaytestReport::NormalizeSeverity(const FString& Severity, TConstArrayView<FName> AllowedSeverities)
{
	static const TCHAR* const Extra[] = { TEXT("note") };
	return NormalizeId(Severity, AllowedSeverities, TEXT("note"), MakeArrayView(Extra));
}

FString PlaytestReport::ClampMessage(const FString& Message, int32 MaxChars)
{
	const int32 Max = FMath::Max(0, MaxChars);
	return Message.Len() > Max ? Message.Left(Max) : Message;
}

FString PlaytestReport::TailLines(const FString& Text, int32 MaxLines)
{
	if (MaxLines <= 0 || Text.IsEmpty())
	{
		return FString();
	}
	TArray<FString> Lines;
	Text.ParseIntoArrayLines(Lines, false);
	if (Lines.Num() > 0 && Lines.Last().IsEmpty())
	{
		Lines.Pop(); // the text's final newline
	}
	const int32 First = FMath::Max(0, Lines.Num() - MaxLines);
	return FString::Join(TArrayView<const FString>(Lines).RightChop(First), TEXT("\n"));
}

FString PlaytestReport::ReadLogTail(const FString& Path, int32 MaxLines, int64 MaxBytes)
{
	if (Path.IsEmpty() || MaxLines <= 0)
	{
		return FString();
	}
	// FILEREAD_AllowWrite: the log is open for writing by this process.
	TUniquePtr<FArchive> Reader(IFileManager::Get().CreateFileReader(*Path, FILEREAD_AllowWrite | FILEREAD_Silent));
	if (!Reader)
	{
		return FString();
	}
	const int64 Total = Reader->TotalSize();
	const int64 Start = FMath::Max<int64>(0, Total - FMath::Max<int64>(1, MaxBytes));
	const int64 Count = Total - Start;
	if (Count <= 0 || Count > MAX_int32)
	{
		return FString();
	}
	TArray<uint8> Bytes;
	Bytes.SetNumUninitialized((int32)Count);
	Reader->Seek(Start);
	Reader->Serialize(Bytes.GetData(), Count);
	if (Reader->IsError())
	{
		return FString();
	}
	Reader.Reset();

	int32 Offset = 0;
	if (Start == 0 && Bytes.Num() >= 3 && Bytes[0] == 0xEF && Bytes[1] == 0xBB && Bytes[2] == 0xBF)
	{
		Offset = 3; // UTF-8 BOM
	}
	FString Text(FUTF8ToTCHAR((const ANSICHAR*)Bytes.GetData() + Offset, Bytes.Num() - Offset));
	if (Start > 0)
	{
		// Started mid-file: the first (partial) line goes.
		int32 NewLine = INDEX_NONE;
		if (Text.FindChar(TEXT('\n'), NewLine))
		{
			Text.RightChopInline(NewLine + 1);
		}
	}
	return PlaytestPrivacy::ScrubText(TailLines(Text, MaxLines));
}

FString PlaytestReport::CurrentLogPath()
{
	const FString EngineLog = FPlatformOutputDevices::GetAbsoluteLogFilename();
	if (!EngineLog.IsEmpty() && FPaths::FileExists(EngineLog))
	{
		return FPaths::ConvertRelativePathToFull(EngineLog);
	}
	return FString();
}

FString PlaytestReport::ReportFileStem(const FDateTime& Local, const FString& Id)
{
	FString Short = Id.Replace(TEXT("-"), TEXT("")).Left(8).ToLower();
	if (Short.IsEmpty())
	{
		Short = TEXT("report");
	}
	return Local.ToString(TEXT("%Y%m%d-%H%M%S")) + TEXT("_") + Short;
}

FString PlaytestReport::ResolveReportDir(const FString& Subdir)
{
	FString Override;
	if (FParse::Value(FCommandLine::Get(), TEXT("PlaytestFeedbackDir="), Override) && !Override.IsEmpty())
	{
		Override.TrimQuotesInline();
		if (!FPaths::IsRelative(Override))
		{
			FPaths::NormalizeDirectoryName(Override);
			return Override;
		}
	}
	const FString Sub = Subdir.IsEmpty() ? FString(TEXT("Playtest/Feedback")) : Subdir;
	FString Dir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / Sub);
	FPaths::NormalizeDirectoryName(Dir);
	return Dir;
}

int32 PlaytestReport::PruneReports(const FString& Dir, int32 Keep)
{
	TArray<FString> Found;
	IFileManager::Get().FindFiles(Found, *(Dir / TEXT("*.zip")), true, false);
	TArray<FString> Zips;
	for (const FString& Name : Found)
	{
		if (Name.EndsWith(TEXT(".zip"), ESearchCase::IgnoreCase))
		{
			Zips.Add(Name);
		}
	}
	const int32 KeepCount = FMath::Max(0, Keep);
	if (Zips.Num() <= KeepCount)
	{
		return 0;
	}
	Zips.Sort(); // names start with the time stamp: oldest first
	const int32 Remove = Zips.Num() - KeepCount;
	for (int32 I = 0; I < Remove; ++I)
	{
		IFileManager::Get().Delete(*(Dir / Zips[I]), false, true, true);
		IFileManager::Get().Delete(*(Dir / FPaths::GetBaseFilename(Zips[I]) + TEXT(".png")), false, true, true);
	}
	return Remove;
}

FString PlaytestReport::ToJsonString(const TSharedRef<FJsonObject>& Object)
{
	FString Out;
	const TSharedRef<TJsonWriter<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>> Writer = TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out);
	FJsonSerializer::Serialize(Object, Writer);
	return Out;
}

namespace
{
	TSharedPtr<FJsonValue> ScrubJsonValue(const TSharedPtr<FJsonValue>& Value);

	void ScrubJsonObject(const TSharedPtr<FJsonObject>& Object)
	{
		if (!Object.IsValid())
		{
			return;
		}
		for (auto& Pair : Object->Values)
		{
			Pair.Value = ScrubJsonValue(Pair.Value);
		}
	}

	/** Provider state can carry paths and names too: every string value goes through ScrubText. */
	TSharedPtr<FJsonValue> ScrubJsonValue(const TSharedPtr<FJsonValue>& Value)
	{
		if (!Value.IsValid())
		{
			return Value;
		}
		switch (Value->Type)
		{
		case EJson::String:
			return MakeShared<FJsonValueString>(PlaytestPrivacy::ScrubText(Value->AsString()));
		case EJson::Object:
			ScrubJsonObject(Value->AsObject());
			return Value;
		case EJson::Array:
		{
			TArray<TSharedPtr<FJsonValue>> Items;
			for (const TSharedPtr<FJsonValue>& Item : Value->AsArray())
			{
				Items.Add(ScrubJsonValue(Item));
			}
			return MakeShared<FJsonValueArray>(Items);
		}
		default:
			return Value;
		}
	}
}

TSharedRef<FJsonObject> PlaytestReport::BuildReportJson(const FReportHeader& Header, const FReportRules& Rules,
	TSharedPtr<FJsonObject> State, TSharedPtr<FJsonObject> Platform, TSharedPtr<FJsonObject> Perf,
	const TArray<TSharedPtr<FJsonValue>>* Inputs)
{
	const TSharedRef<FJsonObject> Report = MakeShared<FJsonObject>();
	Report->SetStringField(TEXT("schema"), Schema);
	Report->SetStringField(TEXT("id"), Header.Id.ToLower());
	Report->SetStringField(TEXT("created_utc"), Header.CreatedUtc.ToIso8601()); // YYYY-MM-DDTHH:MM:SS.mmmZ
	Report->SetStringField(TEXT("category"), NormalizeCategory(Header.Category, Rules.Categories));
	Report->SetStringField(TEXT("severity"), NormalizeSeverity(Header.Severity, Rules.Severities));

	TArray<TSharedPtr<FJsonValue>> Tags;
	for (const FString& Tag : Header.Tags)
	{
		const FString Clean = PlaytestPrivacy::ScrubText(Tag.TrimStartAndEnd()).Left(64);
		if (!Clean.IsEmpty() && Tags.Num() < 32)
		{
			Tags.Add(MakeShared<FJsonValueString>(Clean));
		}
	}
	Report->SetArrayField(TEXT("tags"), Tags);
	Report->SetStringField(TEXT("message"), ClampMessage(PlaytestPrivacy::ScrubText(Header.Message), Rules.MaxMessageChars));
	Report->SetStringField(TEXT("source"), PlaytestFeedback::SourceToString(Header.Source));

	const FPlaytestBuildStamp& Stamp = FPlaytestBuildStamp::Get();
	const TSharedRef<FJsonObject> Build = MakeShared<FJsonObject>();
	Build->SetStringField(TEXT("sha"), Stamp.Sha);
	Build->SetStringField(TEXT("branch"), Stamp.Branch);
	Build->SetStringField(TEXT("date"), Stamp.Date);
	Build->SetStringField(TEXT("version"), Stamp.Version);
	Build->SetStringField(TEXT("config"), Stamp.Config);
	Report->SetObjectField(TEXT("build"), Build);

	Report->SetStringField(TEXT("install_id"), Header.InstallId);
	Report->SetStringField(TEXT("session_id"), Header.SessionId);
	if (Platform.IsValid())
	{
		Report->SetObjectField(TEXT("platform"), Platform);
	}
	const TSharedPtr<FJsonObject> CleanState = State.IsValid() ? State : MakeShared<FJsonObject>();
	ScrubJsonObject(CleanState);
	Report->SetObjectField(TEXT("state"), CleanState);
	if (Perf.IsValid())
	{
		Report->SetObjectField(TEXT("perf"), Perf);
	}
	Report->SetArrayField(TEXT("inputs"), Inputs ? *Inputs : TArray<TSharedPtr<FJsonValue>>());

	const TSharedRef<FJsonObject> Privacy = MakeShared<FJsonObject>();
	Privacy->SetBoolField(TEXT("scrubbed"), true);
	Privacy->SetNumberField(TEXT("consent_version"), Header.ConsentVersion);
	Report->SetObjectField(TEXT("privacy"), Privacy);
	return Report;
}

// --- Writing ----------------------------------------------------------------------------------------------------------------

namespace
{
	void AddTextEntry(TArray<PlaytestReport::FZipEntry>& Entries, const TCHAR* Name, const FString& Text)
	{
		PlaytestReport::FZipEntry& Entry = Entries.AddDefaulted_GetRef();
		Entry.Name = Name;
		FTCHARToUTF8 Utf8(*Text);
		Entry.Data.Append((const uint8*)Utf8.Get(), Utf8.Length());
		Entry.bDeflate = true;
	}

	TArray64<uint8> EncodePng(TArray<FColor>& Pixels, FIntPoint Size)
	{
		TArray64<uint8> Png;
		if (Size.X > 0 && Size.Y > 0 && Pixels.Num() == Size.X * Size.Y)
		{
			for (FColor& C : Pixels)
			{
				C.A = 255; // the captured back buffer's alpha is not coverage
			}
			FImageUtils::PNGCompressImageArray(Size.X, Size.Y, TArrayView64<const FColor>(Pixels.GetData(), Pixels.Num()), Png);
		}
		Pixels.Empty();
		return Png;
	}
}

FPlaytestReportResult PlaytestReport::WriteReport(FReportJob&& Job)
{
	FPlaytestReportResult Result;
	Result.Id = Job.Id;
	if (Job.Dir.IsEmpty() || Job.Stem.IsEmpty() || !Job.ReportJson.EndsWith(TEXT("}")))
	{
		Result.Error = TEXT("invalid job");
		return Result;
	}
	IFileManager::Get().MakeDirectory(*Job.Dir, true);

	// Everything except report.json first: its "attachments" lists them with their sizes.
	TArray<FZipEntry> Files;
	const TArray64<uint8> Png = EncodePng(Job.ShotPixels, Job.ShotSize);
	if (Png.Num() > 0 && Png.Num() < MAX_int32)
	{
		FZipEntry& Shot = Files.AddDefaulted_GetRef();
		Shot.Name = TEXT("screenshot.png");
		Shot.Data.Append(Png.GetData(), (int32)Png.Num());
	}
	{
		const TArray64<uint8> Clean = EncodePng(Job.CleanPixels, Job.CleanSize);
		if (Clean.Num() > 0 && Clean.Num() < MAX_int32)
		{
			FZipEntry& Shot = Files.AddDefaulted_GetRef();
			Shot.Name = TEXT("screenshot_clean.png");
			Shot.Data.Append(Clean.GetData(), (int32)Clean.Num());
		}
	}
	if (!Job.LogPath.IsEmpty())
	{
		const FString Tail = ReadLogTail(Job.LogPath, Job.LogTailLines);
		if (!Tail.IsEmpty())
		{
			AddTextEntry(Files, TEXT("log.txt"), Tail + TEXT("\n"));
		}
	}
	if (!Job.RecentLog.IsEmpty())
	{
		AddTextEntry(Files, TEXT("recent.log"), PlaytestPrivacy::ScrubText(Job.RecentLog));
	}
	TSet<FString> Names;
	for (const FZipEntry& File : Files)
	{
		Names.Add(File.Name);
	}
	for (FPlaytestAttachment& Attachment : Job.Attachments)
	{
		if (!FPlaytestContext::IsValidAttachmentName(Attachment.Name) || Names.Contains(Attachment.Name))
		{
			continue;
		}
		Names.Add(Attachment.Name);
		// Names are [a-z0-9_.-] (validated), so they need no JSON escaping below.
		FZipEntry& File = Files.AddDefaulted_GetRef();
		File.Name = Attachment.Name;
		File.Data = MoveTemp(Attachment.Bytes);
		File.bDeflate = Attachment.bText;
	}
	Job.Attachments.Empty();

	FString AttachmentsJson = TEXT("[");
	for (int32 I = 0; I < Files.Num(); ++I)
	{
		AttachmentsJson += FString::Printf(TEXT("%s{\"name\":\"%s\",\"bytes\":%d}"), I > 0 ? TEXT(",") : TEXT(""), *Files[I].Name, Files[I].Data.Num());
	}
	AttachmentsJson += TEXT("]");
	FString ReportJson = Job.ReportJson.LeftChop(1);
	ReportJson += ReportJson.EndsWith(TEXT("{")) ? TEXT("\"attachments\":") : TEXT(",\"attachments\":");
	ReportJson += AttachmentsJson;
	ReportJson += TEXT("}");

	TArray<FZipEntry> Entries;
	Entries.Reserve(Files.Num() + 1);
	AddTextEntry(Entries, TEXT("report.json"), ReportJson);
	Entries.Append(MoveTemp(Files));

	TArray<uint8> Zip;
	if (!WriteZip(Entries, Zip))
	{
		Result.Error = TEXT("zip too large");
		return Result;
	}
	Entries.Empty();

	Result.ZipPath = Job.Dir / Job.Stem + TEXT(".zip");
	const FString TempPath = Result.ZipPath + TEXT(".tmp");
	if (!FFileHelper::SaveArrayToFile(Zip, *TempPath))
	{
		IFileManager::Get().Delete(*TempPath, false, true, true);
		Result.Error = FString::Printf(TEXT("could not write %s"), *FPaths::GetCleanFilename(TempPath));
		return Result;
	}
	if (!IFileManager::Get().Move(*Result.ZipPath, *TempPath, /*Replace*/ true, /*EvenIfReadOnly*/ true))
	{
		IFileManager::Get().Delete(*TempPath, false, true, true);
		Result.Error = FString::Printf(TEXT("could not rename %s"), *FPaths::GetCleanFilename(TempPath));
		return Result;
	}
	if (Png.Num() > 0)
	{
		const FString PngPath = Job.Dir / Job.Stem + TEXT(".png");
		if (FFileHelper::SaveArrayToFile(Png, *PngPath))
		{
			Result.PngPath = PngPath;
		}
	}
	PruneReports(Job.Dir, Job.MaxLocalReports);
	Result.bOk = true;
	return Result;
}
