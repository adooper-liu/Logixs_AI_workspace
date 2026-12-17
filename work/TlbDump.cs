// Dump type library: interface/coClass names and members of JMP's jmp.tlb
using System;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;

public class TlbDump {
  [DllImport("oleaut32.dll", CharSet = CharSet.Unicode, PreserveSig = false)]
  static extern void LoadTypeLibEx(string name, int kind, out ITypeLib tlb);

  public static void Main(string[] args) {
    LoadTypeLibEx(args[0], 2 /*RegKind.Default*/, out ITypeLib tlb);
    int n = tlb.GetTypeInfoCount();
    for (int i = 0; i < n; i++) {
      tlb.GetDocumentation(i, out string name, out string doc, out int ctx, out string help);
      tlb.GetTypeInfo(i, out ITypeInfo ti);
      ti.GetTypeAttr(out IntPtr pAttr);
      var attr = (TYPEATTR)Marshal.PtrToStructure(pAttr, typeof(TYPEATTR));
      string kind = attr.typekind switch {
        TYPEKIND.TKIND_INTERFACE => "iface",
        TYPEKIND.TKIND_DISPATCH => "disp",
        TYPEKIND.TKIND_COCLASS => "coclass",
        TYPEKIND.TKIND_ENUM => "enum",
        _ => attr.typekind.ToString(),
      };
      Console.WriteLine($"[{i}] {kind,-7} {name}  // {doc}");
      if (attr.typekind == TYPEKIND.TKIND_INTERFACE || attr.typekind == TYPEKIND.TKIND_DISPATCH) {
        for (int f = 0; f < attr.cFuncs; f++) {
          IntPtr pFunc = IntPtr.Zero;
          ti.GetFuncDesc(f, out pFunc);
          var fd = (FUNCDESC)Marshal.PtrToStructure(pFunc, typeof(FUNCDESC));
          string[] names = new string[fd.cParams + 1];
          int pcalled;
          ti.GetNames(fd.memid, names, names.Length, out pcalled);
          string pars = "";
          for (int p = 1; p < pcalled; p++) pars += (p > 1 ? ", " : "") + names[p];
          string kindF = fd.invkind == INVOKEKIND.INVOKE_FUNC ? "meth" : (fd.invkind == INVOKEKIND.INVOKE_PROPERTYGET ? "get " : "set ");
          Console.WriteLine($"      {kindF} {names[0]}({pars})");
          ti.ReleaseFuncDesc(pFunc);
        }
      } else if (attr.typekind == TYPEKIND.TKIND_COCLASS) {
        for (int f = 0; f < attr.cImplTypes; f++) {
          ti.GetRefTypeOfImplType(f, out int href);
          ti.GetRefTypeInfo(href, out ITypeInfo refTi);
          refTi.GetDocumentation(-1, out string rname, out _, out _, out _);
          Console.WriteLine($"      implements {rname}");
        }
      }
      ti.ReleaseTypeAttr(pAttr);
    }
  }
}
