/** Aviso para perfiles sin acceso al IRC (perfil Consulta). */
export default function NoIrcAccess({ what = "el Índice de Riesgo en la Contratación" }: { what?: string }) {
  return (
    <div className="callout-info mt-8 max-w-prose" role="note" data-testid="no-irc-access">
      <p className="font-semibold">Su perfil no incluye {what}</p>
      <p className="mt-1 text-sm">El IRC es una vista previa interna disponible para los perfiles Analista y Administrador. Si lo necesita para su trabajo,
        pida al administrador que revise su perfil. Los datos públicos de contratación siguen disponibles.</p>
    </div>
  );
}
