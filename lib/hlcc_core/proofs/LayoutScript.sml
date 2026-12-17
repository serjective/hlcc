open HolKernel Parse boolLib bossLib YugoGoalsLayout;
val _ = load "intLib";
open wordsTheory wordsLib integerTheory integer_wordTheory arithmeticTheory;
val _ = new_theory "Layout";

val masks = List.tabulate (32, fn k =>
  SIMP_RULE (srw_ss()) [] (INST_TYPE [alpha |-> ``:64``] (Q.SPECL [`v`, [QUOTE (Int.toString k)]] yugo_and_mask)));
val i2w_num = prove(``!n. (i2w (&n) : 'a word) = n2w n``, simp [i2w_def]);
val masks2 = masks @ map (ONCE_REWRITE_RULE [WORD_AND_COMM]) masks;
val w2n_mod64 = prove(``!w:word64. w2n w MOD 18446744073709551616 = w2n w``,
  gen_tac >> assume_tac (Q.SPEC `w` (INST_TYPE [alpha |-> ``:64``] w2n_lt)) >> fs []);

(* low_bits_are_remainder. The goal lists the 32 alignments, so each case has a constant
   mask: the mask theorem gives the remainder and linear arithmetic relates it to the
   compiler's truncating division. *)
val y_hlcc_5fcore_2elow_5fbits_5fare_5fremainder = store_thm("y_hlcc_5fcore_2elow_5fbits_5fare_5fremainder", YugoGoalsLayout.y_hlcc_5fcore_2elow_5fbits_5fare_5fremainder,
  (rpt strip_tac >> rpt BasicProvers.VAR_EQ_TAC >> full_simp_tac bool_ss [])
  >> (qpat_x_assum `!y_s. _` (fn definition => first_x_assum (fn th =>
        (* is_alignment applied to the alignment; its generated name is not stable. *)
        if is_comb (concl th) andalso is_var (rator (concl th))
        then strip_assume_tac (REWRITE_RULE [definition] th) else NO_TAC))
   >> BasicProvers.VAR_EQ_TAC
   >> qpat_x_assum `_ <> _ - _` mp_tac
   >> asm_simp_tac (srw_ss()) ([yugo_and_def, yugo_div_def, i2w_num, w2n_mod64] @ masks2)
   >> rpt (pop_assum mp_tac) >> intLib.ARITH_TAC));
val _ = export_theory();
