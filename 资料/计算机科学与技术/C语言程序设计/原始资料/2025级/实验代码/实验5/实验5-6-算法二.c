#include <stdio.h>

void printTriangle(int n);

void printTriangle(int n){
	int i=1,j=1;
	for(i=1;i<=n;i++){
		for(j=1;j<=n;j++){
			if(i>j){
				printf(" ");
			}else{
				printf("*");
			}
		}
		printf("\n");
	}
}
int main()
{
	int n;
	printf("请输入一个正整数n\n");
	scanf("%d",&n);
	printTriangle(n);
	return 0;
}
