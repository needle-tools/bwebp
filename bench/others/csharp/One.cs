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
            picture.Save(o, quality <= 100
                ? new WebpEncoder { FileFormat = WebpFileFormatType.Lossy, Quality = (int)quality, Method = (WebpEncodingMethod)(effort % 100), SkipMetadata = true }
                : new WebpEncoder { FileFormat = WebpFileFormatType.Lossless, Method = (WebpEncodingMethod)(effort % 100), TransparentColorMode = WebpTransparentColorMode.Preserve, SkipMetadata = true });
            if (o.Length > (long)room) return 0;
            o.GetBuffer().AsSpan(0, (int)o.Length).CopyTo(new Span<byte>(data, (int)room));
            return (uint)o.Length;
        }
        catch { return 0; }
    }

    // An animation. The file replaces the frames in data.
    [UnmanagedCallersOnly(EntryPoint = "bwebp_film")]
    public static uint Film(byte* data, ulong room, uint w, uint h, uint count, uint ms, uint quality, uint effort)
    {
        try
        {
            int size = (int)(w * h * 4);
            using var film = Image.LoadPixelData<Rgba32>(How, new ReadOnlySpan<byte>(data, size), (int)w, (int)h);
            for (int i = 1; i < count; i++)
            {
                using var next = Image.LoadPixelData<Rgba32>(How, new ReadOnlySpan<byte>(data + (long)size * i, size), (int)w, (int)h);
                film.Frames.AddFrame(next.Frames.RootFrame);
            }
            foreach (var frame in film.Frames)
            {
                var about = frame.Metadata.GetWebpMetadata();
                about.FrameDelay = ms;
                about.BlendMethod = WebpBlendMethod.Source;
            }
            using var o = new MemoryStream();
            film.Save(o, quality <= 100
                ? new WebpEncoder { FileFormat = WebpFileFormatType.Lossy, Quality = (int)quality, Method = (WebpEncodingMethod)(effort % 100), SkipMetadata = true }
                : new WebpEncoder { FileFormat = WebpFileFormatType.Lossless, Method = (WebpEncodingMethod)(effort % 100), TransparentColorMode = WebpTransparentColorMode.Preserve, SkipMetadata = true });
            if (o.Length > (long)room) return 0;
            o.GetBuffer().AsSpan(0, (int)o.Length).CopyTo(new Span<byte>(data, (int)room));
            return (uint)o.Length;
        }
        catch { return 0; }
    }
}
