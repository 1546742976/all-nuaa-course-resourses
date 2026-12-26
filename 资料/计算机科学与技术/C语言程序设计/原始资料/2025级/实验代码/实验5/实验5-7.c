#include <stdio.h>

void pr_rev(int x);

void pr_rev(int x){
	if(x/10==0){
		printf("%d\n",x);
		return;
	}
	printf("%d",x%10);
	pr_rev(x/10);
}

int main(){
	int n;
	printf("Please intput a number\n");
	scanf("%d",&n);
	pr_rev(n);
	return 0;
}
