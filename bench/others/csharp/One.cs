using System; using System.IO;
using System.Runtime.InteropServices;
using SixLabors.ImageSharp;
using SixLabors.ImageSharp.Formats.Webp;
using SixLabors.ImageSharp.PixelFormats;

public static unsafe class One
{
    static readonly Configuration How = new(new WebpConfigurationModule()) { MaxDegreeOfParallelism = 1 };

    [UnmanagedCallersOnly(EntryPoint = "bwebp_file")]
    public static uint File(byte* data, ulong room, uint w, uint h, uint quality, uint effort, uint exact)
    {
        try
        {
            using var picture = Image.LoadPixelData<Rgba32>(How, new ReadOnlySpan<byte>(data, (int)(w * h * 4)), (int)w, (int)h);
            using var o = new MemoryStream();
            picture.Save(o, new WebpEncoder { FileFormat = WebpFileFormatType.Lossless, Method = (WebpEncodingMethod)(effort % 100), TransparentColorMode = WebpTransparentColorMode.Preserve, SkipMetadata = true });
            if (o.Length > (long)room) return 0;
            o.GetBuffer().AsSpan(0, (int)o.Length).CopyTo(new Span<byte>(data, (int)room));
            return (uint)o.Length;
        }
        catch { return 0; }
    }
}
