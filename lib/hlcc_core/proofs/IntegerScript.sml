open HolKernel Parse boolLib bossLib YugoGoalsInteger;
val _ = load "intLib";
open wordsTheory wordsLib integerTheory integer_wordTheory arithmeticTheory;
val _ = new_theory "Integer";

(* two_to. Its generated definition is a chain of 64 conditionals; evaluating it at
   each width gives the 65 values, and below 64 they are the powers of two. Generated
   names such as y_spec1 are not stable, so the definition is found by its shape. *)
fun two_to_facts definition = List.tabulate (65, fn k =>
  CONV_RULE (RAND_CONV EVAL) (SPEC (intSyntax.term_of_int (Arbint.fromInt k)) definition));
fun below_conv tm = (numLib.BOUNDED_FORALL_CONV EVAL THENC RAND_CONV below_conv) tm handle HOL_ERR _ => ALL_CONV tm;
val two_to_tac : tactic =
  qpat_x_assum `!y_s. _ = _` (fn definition => fn (asl, w) =>
     let val facts = two_to_facts definition
         val spec = rator (lhs (concl (hd facts)))
         val cases = below_conv ``!n. n < 64 ==> (^spec (&n) = &(2 ** n))``
         val all = EQ_MP (SYM cases) (EQT_ELIM (REWRITE_CONV facts (rhs (concl cases))))
     in assume_tac all (asl, w) end);
val amount_tac : tactic =
  two_to_tac
  >> `?n. y_input_5fby_5f2 = &n` by metis_tac [NUM_POSINT_EXISTS] >> rpt BasicProvers.VAR_EQ_TAC >> fs []
  >> qpat_assum `!k. k < 64 ==> _` (fn powers => first_assum (fn below => assume_tac (MATCH_MP powers below)));

val i2w_num = prove(``!n. (i2w (&n) : 'a word) = n2w n``, simp [i2w_def]);
val w2n_mod64 = prove(``!w:word64. w2n w MOD 18446744073709551616 = w2n w``,
  gen_tac >> assume_tac (Q.SPEC `w` (INST_TYPE [alpha |-> ``:64``] w2n_lt)) >> fs []);
val trunc_mod = prove(``!x:int. 0 <= x ==> (x - x / 18446744073709551616 * 18446744073709551616 = x % 18446744073709551616)``,
  rpt strip_tac >> qspec_then `18446744073709551616` mp_tac INT_DIVISION >> simp [] >>
  disch_then (qspec_then `x` strip_assume_tac) >> intLib.ARITH_TAC);
val division_64 = prove(``!x:num. &(x MOD 18446744073709551616) = &x - &(x DIV 18446744073709551616 * 18446744073709551616) : int``,
  gen_tac >> qspec_then `18446744073709551616` mp_tac DIVISION >> simp [] >>
  disch_then (qspec_then `x` strip_assume_tac) >>
  qabbrev_tac `d = x DIV 18446744073709551616` >> qabbrev_tac `r = x MOD 18446744073709551616` >>
  intLib.ARITH_TAC);
val shl_num = prove(``!m n. n < 64 ==> (w2n (yugo_shl (n2w m : word64) (n2w n : word64)) = (m * 2 ** n) MOD 18446744073709551616)``,
  rpt strip_tac >> simp [yugo_shl_def, WORD_MUL_LSL, word_mul_n2w] >> simp [MOD_MOD]);
val shr_num = prove(``!m n. n < 64 /\ m < 18446744073709551616 ==> (w2n (yugo_lshr (n2w m : word64) (n2w n : word64)) = m DIV 2 ** n)``,
  rpt strip_tac >> simp [yugo_lshr_def, w2n_lsr]);

val floor_negative = prove(``!a p. 0 < p ==> (-&a / &p = -&((a + p - 1) DIV p) : int)``,
  rpt strip_tac >> irule INT_DIV_UNIQUE >> simp [] >>
  qspec_then `p` mp_tac DIVISION >> simp [] >>
  disch_then (qspec_then `a + p - 1` strip_assume_tac) >>
  `(a + p - 1) MOD p < p` by simp [] >>
  qabbrev_tac `d = (a + p - 1) DIV p` >> qabbrev_tac `r = (a + p - 1) MOD p` >>
  qexists_tac `&p - 1 - &r` >>
  `-&d * &p = -&(p * d) : int` by (rewrite_tac [GSYM INT_NEG_LMUL, INT_MUL] >> metis_tac [MULT_COMM]) >> pop_assum SUBST1_TAC >>
  qabbrev_tac `dp = p * d` >>
  `a + p = dp + r + 1` by decide_tac >> `&a + &p = &dp + &r + 1 : int` by simp [INT_ADD] >>
  `&r < &p : int` by simp [] >> intLib.ARITH_TAC);
val signed_reading = prove(``!j. -9223372036854775808 <= j /\ j < 9223372036854775808 ==>
    ((if &w2n (i2w j : word64) >= 9223372036854775808 then &w2n (i2w j : word64) - 18446744073709551616 else &w2n (i2w j : word64)) = j)``,
  rpt strip_tac >> Cases_on `0 <= j`
  >- (`?a. j = &a` by metis_tac [NUM_POSINT_EXISTS] >> gvs [i2w_num] >> intLib.ARITH_TAC)
  >> `?a. j = -&a` by (qexists_tac `Num (-j)` >> intLib.ARITH_TAC) >> gvs [i2w_def, word_2comp_n2w]
  >> `a <= 9223372036854775808 /\ 0 < a` by intLib.ARITH_TAC >> simp [] >> intLib.ARITH_TAC);
val floor_in_range = prove(``!v p. 0 < p /\ -9223372036854775808 <= v /\ v < 9223372036854775808 ==>
    -9223372036854775808 <= v / &p /\ v / &p < 9223372036854775808``,
  rpt gen_tac >> strip_tac >> Cases_on `0 <= v`
  >- (`?a. v = &a` by metis_tac [NUM_POSINT_EXISTS] >> gvs [INT_DIV] >>
      `a DIV p <= a` by simp [DIV_LESS_EQ] >> intLib.ARITH_TAC)
  >> `?a. v = -&a` by (qexists_tac `Num (-v)` >> intLib.ARITH_TAC) >> gvs [floor_negative]
  >> `0 < a /\ a <= 9223372036854775808` by intLib.ARITH_TAC
  >> `(a + p - 1) DIV p <= a` by (simp [DIV_LE_X] >> `a <= a * p` by simp [] >> simp [LEFT_ADD_DISTRIB] >> decide_tac)
  >> intLib.ARITH_TAC);
val ashr_floor = prove(``!v n. n < 64 /\ -9223372036854775808 <= v /\ v < 9223372036854775808 ==>
    (yugo_ashr (i2w v : word64) (n2w n : word64) = i2w (v / &(2 ** n)))``,
  rpt strip_tac >> simp [yugo_ashr_def] >>
  qspecl_then [`n`, `v`] mp_tac (INST_TYPE [alpha |-> ``:64``] i2w_DIV) >>
  simp [integer_wordTheory.INT_MIN_def, integer_wordTheory.INT_MAX_def, wordsTheory.INT_MIN_def, INT_EXP] >>
  strip_tac >> irule EQ_SYM >> first_x_assum irule >> intLib.ARITH_TAC);
val below_limit = prove(``!x:int. x <= 9223372036854775807 ==> x < 9223372036854775808``, intLib.ARITH_TAC);
val nonnegative = prove(``!v:int. 0 <= v ==> v >= 0 /\ ~(v < 0)``, intLib.ARITH_TAC);
val negative = prove(``!v:int. ~(0 <= v) ==> ?a. (v = -&a) /\ 0 < a``,
  rpt strip_tac >> qexists_tac `Num (-v)` >> intLib.ARITH_TAC);
val rounded_dividend = prove(``!a p. 0 < p ==> (&a + &p - 1 = &(a + p - 1) : int) /\ ~(-&a >= 0i /\ 0 < a) /\ ~(&(a + p - 1) < 0i)``,
  rpt strip_tac >> TRY (pop_assum mp_tac >> pop_assum mp_tac >> intLib.ARITH_TAC) >>
  `&(a + p - 1) + 1 = &a + &p : int` by simp [INT_ADD] >> pop_assum mp_tac >>
  qabbrev_tac `z = &(a + p - 1) : int` >> intLib.ARITH_TAC);

val y_hlcc_5fcore_2eshift_5fleft_5fmultiplies = store_thm("y_hlcc_5fcore_2eshift_5fleft_5fmultiplies", YugoGoalsInteger.y_hlcc_5fcore_2eshift_5fleft_5fmultiplies,
  (rpt strip_tac >> rpt BasicProvers.VAR_EQ_TAC >> full_simp_tac bool_ss [])
  >> amount_tac
  >> `?m. y_input_5fword_5f1 = &m` by metis_tac [NUM_POSINT_EXISTS] >> rpt BasicProvers.VAR_EQ_TAC >> fs []
  >> qpat_x_assum `_ <> _` mp_tac >> asm_simp_tac (srw_ss()) [i2w_num, shl_num, yugo_div_def, INT_MUL, trunc_mod, division_64]);

val y_hlcc_5fcore_2eshift_5fright_5fdivides = store_thm("y_hlcc_5fcore_2eshift_5fright_5fdivides", YugoGoalsInteger.y_hlcc_5fcore_2eshift_5fright_5fdivides,
  (rpt strip_tac >> rpt BasicProvers.VAR_EQ_TAC >> full_simp_tac bool_ss [])
  >> amount_tac
  >> `?m. y_input_5fword_5f1 = &m` by metis_tac [NUM_POSINT_EXISTS] >> rpt BasicProvers.VAR_EQ_TAC >> fs []
  >> `m < 18446744073709551616` by simp [] >> `m DIV 2 ** n <= m` by simp [DIV_LESS_EQ]
  >> `m DIV 2 ** n < 18446744073709551616` by decide_tac
  >> qpat_x_assum `_ <> _` mp_tac >> asm_simp_tac (srw_ss()) [i2w_num, shr_num, yugo_div_def, INT_DIV]);

val y_hlcc_5fcore_2esigned_5fshift_5fright_5ffloors = store_thm("y_hlcc_5fcore_2esigned_5fshift_5fright_5ffloors", YugoGoalsInteger.y_hlcc_5fcore_2esigned_5fshift_5fright_5ffloors,
  (rpt strip_tac >> rpt BasicProvers.VAR_EQ_TAC >> full_simp_tac bool_ss [])
  >> amount_tac
  >> qabbrev_tac `v = y_input_5fvalue_5f1` >> `0 < 2n ** n` by simp [] >> qabbrev_tac `p = 2n ** n`
  >> `v < 9223372036854775808` by (irule below_limit >> simp [])
  >> `yugo_ashr (i2w v : word64) (i2w (&n) : word64) = i2w (v / &p)` by (qspecl_then [`v`, `n`] mp_tac ashr_floor >> simp [i2w_num, Abbr `p`])
  >> `-9223372036854775808 <= v / &p /\ v / &p < 9223372036854775808` by (qspecl_then [`v`, `p`] mp_tac floor_in_range >> simp [])
  >> drule_all signed_reading >> qpat_x_assum `_ <> _` mp_tac
  >> asm_simp_tac (srw_ss()) [w2n_mod64, yugo_div_def]
  >> Cases_on `0 <= v`
  >- (drule nonnegative >> strip_tac >> `p <> 0` by decide_tac >> asm_simp_tac (srw_ss()) [])
  >> drule negative >> strip_tac >> qspecl_then [`a`, `p`] mp_tac rounded_dividend >> asm_rewrite_tac [] >> strip_tac
  >> `p <> 0` by decide_tac >> full_simp_tac (srw_ss()) [floor_negative, INT_DIV]);
val _ = export_theory();
