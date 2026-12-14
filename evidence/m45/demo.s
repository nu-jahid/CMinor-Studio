	.file	"module.ll"
	.text
	.p2align	4                               # -- Begin function cm.fn.0
	.type	cm.fn.0,@function
cm.fn.0:                                # @cm.fn.0
	.cfi_startproc
# %bb.0:                                # %entry
	movl	%edi, -4(%rsp)
	movl	-4(%rsp), %eax
	imull	-4(%rsp), %eax
	retq
.Lfunc_end0:
	.size	cm.fn.0, .Lfunc_end0-cm.fn.0
	.cfi_endproc
                                        # -- End function
	.globl	main                            # -- Begin function main
	.p2align	4
	.type	main,@function
main:                                   # @main
	.cfi_startproc
# %bb.0:                                # %entry
	subq	$24, %rsp
	.cfi_def_cfa_offset 32
	movl	$0, 20(%rsp)
	movl	$1, 16(%rsp)
.LBB1_1:                                # %loop.cond.1
                                        # =>This Inner Loop Header: Depth=1
	cmpl	$3, 16(%rsp)
	setle	%al
	andb	$1, %al
	movzbl	%al, %eax
	cmpl	$0, %eax
	je	.LBB1_4
# %bb.2:                                # %loop.body.2
                                        #   in Loop: Header=BB1_1 Depth=1
	movl	20(%rsp), %eax
	movl	%eax, 12(%rsp)                  # 4-byte Spill
	movl	16(%rsp), %edi
	callq	cm.fn.0
	movl	%eax, %ecx
	movl	12(%rsp), %eax                  # 4-byte Reload
	addl	%ecx, %eax
	movl	%eax, 20(%rsp)
# %bb.3:                                # %loop.update.4
                                        #   in Loop: Header=BB1_1 Depth=1
	movl	16(%rsp), %eax
	addl	$1, %eax
	movl	%eax, 16(%rsp)
	jmp	.LBB1_1
.LBB1_4:                                # %loop.end.3
	cmpl	$14, 20(%rsp)
	setne	%al
	andb	$1, %al
	movzbl	%al, %eax
	cmpl	$0, %eax
	je	.LBB1_6
# %bb.5:                                # %if.then.5
	movl	$1, %eax
	addq	$24, %rsp
	.cfi_def_cfa_offset 8
	retq
.LBB1_6:                                # %if.end.7
	.cfi_def_cfa_offset 32
	xorl	%eax, %eax
	addq	$24, %rsp
	.cfi_def_cfa_offset 8
	retq
.Lfunc_end1:
	.size	main, .Lfunc_end1-main
	.cfi_endproc
                                        # -- End function
	.section	".note.GNU-stack","",@progbits
