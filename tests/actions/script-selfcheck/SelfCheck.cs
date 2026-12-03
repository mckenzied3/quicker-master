using System;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using Quicker.Public;

// 自检动作：纯计算、不弹窗；同时把结果写到临时文件，便于命令行验证。
public static string Exec(IStepContext context)
{
    string input = context.GetVarValue("inputText") as string;
    if (string.IsNullOrEmpty(input)) input = "quicker-master";

    using (var sha = SHA256.Create())
    {
        byte[] bytes = sha.ComputeHash(Encoding.UTF8.GetBytes(input));
        var sb = new StringBuilder(bytes.Length * 2);
        foreach (byte b in bytes) sb.Append(b.ToString("x2"));

        string digest = sb.ToString();
        context.SetVarValue("digest", digest);
        context.SetVarValue("rtn", "OK: " + digest);

        string inputB64 = Convert.ToBase64String(Encoding.UTF8.GetBytes(input));
        string outPath = Path.Combine(Path.GetTempPath(), "quicker-master-selfcheck.txt");
        File.WriteAllText(
            outPath,
            "input_b64=" + inputB64 + "\n" +
            "digest=" + digest + "\n" +
            "utc=" + DateTime.UtcNow.ToString("o") + "\n",
            new UTF8Encoding(false));

        return "OK";
    }
}
